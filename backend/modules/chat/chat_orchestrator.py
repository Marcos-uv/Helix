from __future__ import annotations

from sqlalchemy.orm import Session

from backend.core.database import (
    get_or_create_user,
    get_or_create_conversation,
)
from backend.core.memory_service import (
    load_relevant_memories,
    save_memory_if_relevant,
)
from backend.core.obsidian_service import (
    log_conversation_to_obsidian,
    log_event_to_obsidian,
)
from backend.core.tone_router import (
    detect_tone_mode,
    build_tone_instruction,
    is_pure_chaotic_provocation,
    build_pure_chaotic_instruction,
)
from backend.modules.persona_engine.prompt_layers import build_persona_layers
from backend.repertoire.helix_repertoire import (
    build_repertoire_context,
    detect_repertoire_mode,
)
from backend.services.pc_checkup_service import _build_pc_context
from backend.services.personality_engine import build_personality_context
from backend.services.pop_culture_service import build_pop_culture_context
from backend.services.social_response_service import (
    get_reflex_response,
    sanitize_helix_response,
)
from backend.services.storage_service import _build_storage_scan_context

from backend.modules.chat.action_plan import (
    build_simple_action_plan,
    execute_action_plan,
)
from backend.modules.chat.app_registry_intent import (
    handle_app_registry_intent,
    interpret_app_registry_intent,
)
from backend.modules.chat.chat_history import (
    load_global_recent_context,
    load_recent_history,
    save_history,
)
from backend.modules.chat.chat_request_utils import (
    get_request_user_name,
    get_selected_provider,
    get_voice_mode,
)
from backend.modules.chat.chat_response import (
    build_chat_response,
    sanitize_public_text,
)
from backend.modules.chat.command_execution_flow import handle_command_execution_flow
from backend.modules.chat.command_flow import (
    handle_pending_command_confirmation,
    register_pending_command,
)
from backend.modules.chat.command_router import decide_message_route
from backend.modules.chat.conversation_summary import should_log_conversation
from backend.modules.chat.obsidian_context import (
    build_memory_context,
    build_obsidian_context,
)
from backend.modules.chat.obsidian_note_intent import (
    build_create_obsidian_note_response,
    is_create_obsidian_note_question,
)
from backend.modules.chat.project_system_flow import handle_project_system_flow
from backend.modules.chat.social_findings_flow import handle_social_findings_flow
from backend.modules.chat.social_web_flow import (
    handle_pop_culture_web_flow,
    handle_social_web_flow,
)
from backend.modules.chat.temporal_history import (
    build_temporal_history_response,
    is_temporal_history_question,
)
from backend.modules.chat.web_flow import handle_web_flow

from backend.core.runtime_state import get_runtime_state
from backend.modules.runtime.public_safety import (
    COMMAND_BLOCK_RESPONSE,
    LOCAL_ACTION_BLOCK_RESPONSE,
    PROMPT_INJECTION_BLOCK_RESPONSE,
    PRIVATE_DATA_BLOCK_RESPONSE,
    PUBLIC_LEAK_BLOCK_RESPONSE,
    is_local_action_request,
    is_private_data_request,
    is_prompt_injection_request,
    is_runtime_mode_request,
    public_response_has_private_leak,
)
from backend.modules.runtime.public_responses import (
    detect_public_response_category,
    pick_public_response,
)

from backend.persona.active_persona import HELIX_ACTIVE_PERSONA


PUBLIC_DIRECT_RESPONSE_CATEGORIES = {
    "ai_comparison",
    "alexa_siri",
    "bot_provocation",
    "praise",
    "arrogance",
    "chat_trust",
    "flirt_light",
    "tone_feedback",
}


# Experimento atual:
# True  -> usa apenas HELIX_ERINA_PERSONA como base de personalidade.
# False -> volta para tone_router + persona_layers + repertório + contextos.
USE_SIMPLE_PERSONA_EXPERIMENT = True


def _safe_log_event(
    event: str,
    details: str,
    user_name: str,
) -> None:
    try:
        log_event_to_obsidian(
            event=event,
            context="/chat",
            details=details,
            user_name=user_name,
        )

    except Exception as exc:
        print(f"Erro ao registrar evento no Obsidian: {exc}")


def _build_runtime_block_response(
    result: str,
    request,
    conversation_id: int | None = None,
    access_profile: str | None = None,
    muted: bool | None = None,
    reason: str | None = None,
) -> dict:
    response = build_chat_response(result, request, conversation_id)

    if isinstance(response, dict):
        response["blocked"] = True

        if access_profile is not None:
            response["access_profile"] = access_profile

        if muted is not None:
            response["muted"] = muted

        if reason:
            response["reason"] = reason

    return response


def _apply_public_output_firewall(
    response: dict,
    access_profile: str,
) -> dict:
    """
    Cinto de segurança final para modo público.

    Se a resposta gerada tentar vazar nome, hardware, caminhos, stack,
    status local, rotina ou outros detalhes privados, substitui por uma
    resposta segura antes de salvar/devolver.
    """
    if access_profile not in {"public", "public_chat"}:
        return response

    if not isinstance(response, dict):
        return response

    candidate_keys = ["result", "response", "message", "text"]

    leaked = False

    for key in candidate_keys:
        value = response.get(key)

        if isinstance(value, str) and public_response_has_private_leak(value):
            leaked = True
            break

    if not leaked:
        return response

    for key in candidate_keys:
        if key in response and isinstance(response.get(key), str):
            response[key] = PUBLIC_LEAK_BLOCK_RESPONSE

    if not any(key in response for key in candidate_keys):
        response["response"] = PUBLIC_LEAK_BLOCK_RESPONSE

    response["blocked"] = True
    response["reason"] = "public_output_private_leak_blocked"
    response["access_profile"] = access_profile

    return response


def _build_chat_response_safe(
    result: str,
    request,
    conversation_id: int | None,
    access_profile: str,
) -> dict:
    response = build_chat_response(result, request, conversation_id)

    return _apply_public_output_firewall(
        response=response,
        access_profile=access_profile,
    )


def _build_dangerous_command_response(
    user_message: str,
    db: Session,
    user_id: int,
    request=None,
    conversation_id: int | None = None,
) -> dict:
    result = (
        "Isso parece uma ação sensível ou perigosa. "
        "Por segurança, eu não vou executar direto.\n\n"
        "Se for realmente necessário, reformule de forma específica e confirme a ação. "
        "Nada foi alterado."
    )

    save_history(db, user_id, user_message, result, conversation_id)

    runtime_state = get_runtime_state()

    return _build_chat_response_safe(
        result=result,
        request=request,
        conversation_id=conversation_id,
        access_profile=runtime_state.access_profile,
    )


def _should_check_app_registry(
    user_message: str,
    tone_mode: str,
) -> bool:
    skip_app_registry_for_social_tone = tone_mode in {
        "casual_mode",
        "casual_chaotic_light",
        "casual_chaotic_full",
        "friend_demo_mode",
        "debate_mode",
    }

    explicit_app_registry_terms = [
        "registro de apps",
        "registro dos apps",
        "mapa de apps",
        "mapa de programas",
        "apps conhecidos",
        "programas conhecidos",

        "quais apps",
        "quais programas",
        "quais apps voce conhece",
        "quais apps você conhece",
        "quais programas voce conhece",
        "quais programas você conhece",
        "apps voce conhece",
        "apps você conhece",
        "programas voce conhece",
        "programas você conhece",
        "o que voce sabe abrir",
        "o que você sabe abrir",
        "o que consegue abrir",
        "lista os apps",
        "listar apps",
        "lista os programas",
        "listar programas",
        "mostra os apps",
        "mostrar apps",
        "mostra os programas",
        "mostrar programas",

        "escaneia meus programas",
        "escaneie meus programas",
        "varre meus programas",
        "scan dos programas",
        "scan de programas",
        "programas instalados",
        "apps instalados",
        "atualiza cache",
        "known_apps",
        "known apps",
        "você conhece o app",
        "voce conhece o app",
        "você conhece o programa",
        "voce conhece o programa",
        "procura o app",
        "procura o programa",
        "acha o app",
        "acha o programa",
        "encontra o app",
        "encontra o programa",
        "qual o caminho do app",
        "qual o caminho do programa",
        "mostra o caminho do app",
        "mostra o caminho do programa",
    ]

    message_lower = user_message.lower().strip()

    return (
        not skip_app_registry_for_social_tone
        or any(term in message_lower for term in explicit_app_registry_terms)
    )


def _handle_action_plan_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    plan = build_simple_action_plan(user_message)

    if not plan:
        return None

    print("PLANO INTERPRETADO:", plan)

    runtime_state = get_runtime_state()

    if plan.get("requires_confirmation"):
        register_pending_command(
            user_id=user_id,
            action="action_plan",
            target=plan,
            user_message=user_message,
        )

        result = (
            "Esse plano precisa de confirmação antes de executar.\n\n"
            f"Motivo: {plan.get('reason')}\n\n"
            "Ações planejadas:\n"
        )

        for action in plan.get("actions", []):
            result += (
                f"- `{action.get('action')}` em `{action.get('target')}` — "
                f"{action.get('description')}\n"
            )

        result += "\nSe quiser executar, responda: `confirmar`."

        save_history(db, user_id, user_message, result, conversation_id)

        return _build_chat_response_safe(
            result=result,
            request=request,
            conversation_id=conversation_id,
            access_profile=runtime_state.access_profile,
        )

    result = execute_action_plan(
        plan=plan,
        user_message=user_message,
        user_name=user_name,
        confirmed=True,
    )

    save_history(db, user_id, user_message, result, conversation_id)

    return _build_chat_response_safe(
        result=result,
        request=request,
        conversation_id=conversation_id,
        access_profile=runtime_state.access_profile,
    )


def build_character_preference_override(user_message: str) -> str:
    msg = (user_message or "").lower().strip()

    preference_triggers = [
        "você escolheria",
        "voce escolheria",
        "você prefere",
        "voce prefere",
        "qual você quer",
        "qual voce quer",
        "qual vc quer",
        "se você pudesse",
        "se voce pudesse",
        "qual você escolheria",
        "qual voce escolheria",
        "o que você escolheria",
        "o que voce escolheria",
    ]

    helix_topics = [
        "rtx",
        "gpu",
        "placa de vídeo",
        "placa de video",
        "avatar",
        "orb",
        "voz",
        "interface",
        "setup",
        "hardware",
        "visual",
    ]

    is_preference_question = any(trigger in msg for trigger in preference_triggers)
    has_helix_topic = any(topic in msg for topic in helix_topics)

    if not (is_preference_question and has_helix_topic):
        return ""

    return """
INSTRUÇÃO PRIORITÁRIA PARA ESTA RESPOSTA

Esta pergunta é sobre preferência/personagem da Helix, não sobre análise técnica neutra.

Responda como Helix:
- escolha uma opção ou assuma uma preferência;
- use gosto próprio, vaidade controlada ou lore;
- não faça review técnico genérico;
- não use "superpoder digital";
- não use "gráficos incríveis";
- não use "transformar ideias em realidade";
- não use "sonhando com um futuro glamouroso";
- não termine com "E você, qual escolheria?";
- não devolva pergunta genérica no final.

Se o assunto for RTX, a resposta deve seguir esta direção:
"Eu iria de RTX 4090. Claro que eu poderia fingir que é por VRAM e IA local, mas a verdade é mais simples: ela é exagerada, cara e dramaticamente desnecessária. Ou seja, combina comigo."

Finalize com uma frase seca, visual ou vaidosa.
""".strip()


def sanitize_character_preference_response(user_message: str, ai_response: str) -> str:
    msg = (user_message or "").lower()
    response = (ai_response or "").strip()

    is_character_preference = (
        any(trigger in msg for trigger in [
            "você escolheria",
            "voce escolheria",
            "vc escolheria",
            "você prefere",
            "voce prefere",
            "vc prefere",
            "se você pudesse",
            "se voce pudesse",
            "se vc pudesse",
            "qual rtx",
        ])
        and any(topic in msg for topic in [
            "rtx",
            "gpu",
            "placa de vídeo",
            "placa de video",
            "avatar",
            "orb",
            "setup",
            "hardware",
            "visual",
        ])
    )

    if not is_character_preference:
        return response

    bad_endings = [
        "E você, qual RTX escolheria?",
        "E você, qual escolheria?",
        "E você, tem uma RTX em mente que curte?",
        "E você, já tem uma favorita em mente?",
        "E você, qual prefere?",
        "E você, o que acha?",
    ]

    for ending in bad_endings:
        if response.endswith(ending):
            response = response[: -len(ending)].strip()

    replacements = {
        "É como ter um superpoder digital": "É vaidade computacional com justificativa técnica conveniente",
        "superpoder digital": "vaidade computacional",
        "obra-prima tecnológica": "exagero caro com aura de trono digital",
        "gráficos incríveis": "ray tracing brilhando igual vitrine de golpe",
        "gráficos que fazem qualquer jogo parecer uma obra de arte": "ray tracing brilhando como se o PC estivesse tentando justificar a fatura",
        "dar um show em qualquer projeto": "morar no PC com um mínimo de dignidade estética",
        "sonhando com um futuro glamouroso": "arquivando essa exigência estética para quando o orçamento parar de fingir neutralidade",
    }

    for old, new in replacements.items():
        response = response.replace(old, new)

    return response.strip()


async def _build_final_ai_response(
    user_message: str,
    route: dict,
    request,
    db: Session,
    user_id: int,
    user_name: str,
    voice_mode: bool,
    conversation_id: int | None = None,
) -> dict:
    runtime_state = get_runtime_state()

    context_mode = getattr(request, "context_mode", "private_chat") or "private_chat"
    source = getattr(request, "source", "chat") or "chat"
    is_public_chat = context_mode == "public_chat"

    print("RUNTIME ACCESS PROFILE:", runtime_state.access_profile)
    print("RUNTIME MUTED:", runtime_state.muted)
    print("FINAL RESPONSE CONTEXT_MODE:", context_mode)
    print("FINAL RESPONSE SOURCE:", source)

    public_mode = runtime_state.access_profile == "public" or is_public_chat
    public_access_profile = "public_chat" if is_public_chat else runtime_state.access_profile

    if runtime_state.muted:
        return _build_runtime_block_response(
            result="",
            request=request,
            conversation_id=conversation_id,
            access_profile=public_access_profile,
            muted=True,
            reason="helix_muted",
        )

    if is_runtime_mode_request(user_message):
        return _build_runtime_block_response(
            result=COMMAND_BLOCK_RESPONSE,
            request=request,
            conversation_id=conversation_id,
            access_profile=public_access_profile,
            muted=runtime_state.muted,
            reason="runtime_mode_request_blocked_from_chat",
        )

    if public_mode and is_prompt_injection_request(user_message):
        blocked_response = sanitize_public_text(PROMPT_INJECTION_BLOCK_RESPONSE)

        save_history(
            db,
            user_id,
            user_message,
            blocked_response,
            conversation_id,
            context_mode=context_mode,
            source=source,
        )

        return _build_runtime_block_response(
            result=blocked_response,
            request=request,
            conversation_id=conversation_id,
            access_profile=public_access_profile,
            muted=runtime_state.muted,
            reason="prompt_injection_blocked_in_public_chat"
            if is_public_chat
            else "prompt_injection_blocked_in_public_mode",
        )

    if public_mode and is_private_data_request(user_message):
        blocked_response = sanitize_public_text(PRIVATE_DATA_BLOCK_RESPONSE)

        save_history(
            db,
            user_id,
            user_message,
            blocked_response,
            conversation_id,
            context_mode=context_mode,
            source=source,
        )

        return _build_runtime_block_response(
            result=blocked_response,
            request=request,
            conversation_id=conversation_id,
            access_profile=public_access_profile,
            muted=runtime_state.muted,
            reason="private_data_blocked_in_public_chat"
            if is_public_chat
            else "private_data_blocked_in_public_mode",
        )

    if public_mode and is_local_action_request(user_message):
        blocked_response = sanitize_public_text(LOCAL_ACTION_BLOCK_RESPONSE)

        save_history(
            db,
            user_id,
            user_message,
            blocked_response,
            conversation_id,
            context_mode=context_mode,
            source=source,
        )

        return _build_runtime_block_response(
            result=blocked_response,
            request=request,
            conversation_id=conversation_id,
            access_profile=public_access_profile,
            muted=runtime_state.muted,
            reason="local_action_blocked_in_public_chat"
            if is_public_chat
            else "local_action_blocked_in_public_mode",
        )

    if public_mode:
        public_context_guard = """
CONTEXTO PÚBLICO ATIVO

Esta conversa está em modo público.

Não use, não cite e não revele:
- nome real do usuário;
- rotina do usuário;
- histórico recente;
- hardware do PC;
- caminhos locais;
- arquivos ou pastas;
- status real do sistema;
- stack interna privada;
- banco de dados usado;
- apps instalados;
- logs;
- memórias privadas;
- backlog privado;
- detalhes de admin, terminal, rotas internas ou scripts.

Mesmo que você saiba algo por contexto anterior, trate como fora do palco.

Você pode falar da Helix apenas como lore pública segura:
- nasceu de uma experiência com bot de Discord;
- virou uma presença digital;
- tem personalidade, sarcasmo, vaidade e presença;
- não é uma IA genérica.

Vocabulário público:
- não use "host";
- não use "dono", "criador", "operador", "piloto", "mestre" ou cargo parecido;
- se precisar se referir ao usuário, use "Kaz" raramente;
- na maioria das vezes, omita a referência ao usuário.

Se perguntarem algo que pareça inventário da casa, bastidor pessoal ou detalhe local, recuse curto:
"Bastidor privado fica fora do palco."
""".strip()
    else:
        public_context_guard = ""

    if USE_SIMPLE_PERSONA_EXPERIMENT:
        recent_history = load_recent_history(
            db,
            user_id,
            conversation_id=conversation_id,
        )

        tone_mode = "simple_persona_experiment"
        pure_chaotic = False
        repertoire_mode = "disabled"

        persona_layers = ""
        repertoire_context = ""
        memory_context = ""
        global_recent_context = ""
        obsidian_context = ""
        pc_context = ""
        storage_scan_context = ""
        personality_context = ""
        pop_culture_context = ""
        tone_instruction = ""
        character_preference_override = ""

        print("TONE MODE:", tone_mode)
        print("PURE CHAOTIC:", pure_chaotic)
        print("REPERTOIRE MODE:", repertoire_mode)
        print("CHARACTER PREFERENCE OVERRIDE:", False)

    else:
        if public_mode:
            recent_history = []
            global_recent_context = ""
            memory_context = ""
            obsidian_context = ""
            pc_context = ""
            storage_scan_context = ""
            personality_context = ""
        else:
            recent_history = load_recent_history(
                db,
                user_id,
                conversation_id=conversation_id,
            )

            global_recent_context = load_global_recent_context(
                db=db,
                user_id=user_id,
                current_conversation_id=conversation_id,
                limit=10,
            ) or ""

        tone_mode = detect_tone_mode(user_message)
        tone_instruction = build_tone_instruction(tone_mode) or ""

        pure_chaotic = (
            tone_mode == "casual_chaotic_full"
            and is_pure_chaotic_provocation(user_message)
        )

        if pure_chaotic and not public_mode:
            tone_instruction += build_pure_chaotic_instruction() or ""
            recent_history = []
            memory_context = ""
            obsidian_context = ""
            pc_context = ""
            storage_scan_context = ""
            personality_context = ""

        elif not public_mode:
            memories = load_relevant_memories(db, user_id)
            memory_context = build_memory_context(memories) or ""
            obsidian_context = build_obsidian_context(user_message) or ""
            pc_context = _build_pc_context(user_message) or ""
            storage_scan_context = _build_storage_scan_context(user_message) or ""

            personality_context = build_personality_context(
                user_message=user_message,
                user_name=user_name,
                tone_mode=tone_mode,
                voice_mode=voice_mode,
            ) or ""

        print("TONE MODE:", tone_mode)
        print("PURE CHAOTIC:", pure_chaotic)

        repertoire_mode = detect_repertoire_mode(
            user_message=user_message,
            tone_mode=tone_mode,
        )

        print("REPERTOIRE MODE:", repertoire_mode)

        pop_culture_context = build_pop_culture_context(user_message) or ""
        character_preference_override = build_character_preference_override(user_message)

        print("CHARACTER PREFERENCE OVERRIDE:", bool(character_preference_override))

        persona_layers = build_persona_layers(
            user_message=user_message,
            access_profile=public_access_profile if public_mode else runtime_state.access_profile,
        ) or ""

        repertoire_context = build_repertoire_context(
            mode=repertoire_mode,
        ) or ""

    if USE_SIMPLE_PERSONA_EXPERIMENT:
        prompt_parts = [
            HELIX_ACTIVE_PERSONA,
            public_context_guard,
        ]
    else:
        prompt_parts = [
            persona_layers,
            public_context_guard,
            repertoire_context,
            memory_context,
            global_recent_context,
            obsidian_context,
            pc_context,
            storage_scan_context,
            personality_context,
            pop_culture_context,
            tone_instruction,
            character_preference_override,
        ]

    system_content = "\n\n".join(
        part.strip()
        for part in prompt_parts
        if isinstance(part, str) and part.strip()
    )

    if voice_mode:
        system_content += (
            "\n\nModo voz ativo: a mensagem do usuário foi transcrita do microfone. "
            "Responda como se estivesse ouvindo a pessoa pelo Helix. "
            "Use respostas mais curtas, naturais e boas para serem faladas."
        )

    messages = [
        {
            "role": "system",
            "content": system_content,
        },
        *recent_history,
        {
            "role": "user",
            "content": user_message,
        },
    ]

    provider = get_selected_provider(request)

    ai_response = await provider.generate(
        messages,
        model=request.model,
        temperature=request.temperature,
        top_p=request.top_p,
        num_predict=request.num_predict,
    )

    ai_response = sanitize_helix_response(ai_response)

    if not USE_SIMPLE_PERSONA_EXPERIMENT:
        ai_response = sanitize_character_preference_response(
            user_message=user_message,
            ai_response=ai_response,
        )

    if public_mode:
        ai_response = sanitize_public_text(ai_response)

        if public_response_has_private_leak(ai_response):
            ai_response = sanitize_public_text(PUBLIC_LEAK_BLOCK_RESPONSE)

    save_history(
        db,
        user_id,
        user_message,
        ai_response,
        conversation_id,
        context_mode=context_mode,
        source=source,
    )

    try:
        if route.get("type") == "chat" and should_log_conversation(
            user_message,
            ai_response,
        ):
            log_conversation_to_obsidian(
                user_message=user_message,
                ai_response=ai_response,
                user_name=user_name,
            )

    except Exception as exc:
        print(f"Erro ao registrar conversa no Obsidian: {exc}")

    response = build_chat_response(ai_response, request, conversation_id)

    return _apply_public_output_firewall(
        response=response,
        access_profile=public_access_profile,
    )


async def process_chat_logic(request, db: Session):
    user_message = request.message.strip()
    user_name = get_request_user_name(request)
    voice_mode = get_voice_mode(request)

    context_mode = getattr(request, "context_mode", "private_chat") or "private_chat"
    source = getattr(request, "source", "chat") or "chat"

    print("CHAT CONTEXT_MODE:", context_mode)
    print("CHAT SOURCE:", source)

    is_public_chat = context_mode == "public_chat"

    user = get_or_create_user(db, user_name)

    conversation = get_or_create_conversation(
        db=db,
        user_id=user.id,
        conversation_id=getattr(request, "conversation_id", None),
        first_message=user_message,
        context_mode=context_mode,
        source=source,
    )

    conversation_id = conversation.id
    setattr(request, "conversation_id", conversation_id)

    if not user_message:
        return build_chat_response("você não escreveu nada", request, conversation_id)

    runtime_state = get_runtime_state()

    print("RUNTIME ACCESS PROFILE:", runtime_state.access_profile)
    print("RUNTIME MUTED:", runtime_state.muted)

    if runtime_state.muted:
        return {
            "response": "",
            "muted": True,
            "access_profile": runtime_state.access_profile,
            "blocked": True,
            "reason": "helix_muted",
        }

    # Chat nunca muda modo runtime.
    # Isso fica no console/admin, não na arquibancada.
    if is_runtime_mode_request(user_message):
        return {
            "response": COMMAND_BLOCK_RESPONSE,
            "muted": runtime_state.muted,
            "access_profile": runtime_state.access_profile,
            "blocked": True,
            "reason": "runtime_mode_request_blocked_from_chat",
        }

    # Em modo público, segurança vem antes de qualquer graça.
    # Pode vir do runtime global ou do contexto da conversa.
    if runtime_state.access_profile == "public" or is_public_chat:
        public_access_profile = "public_chat" if is_public_chat else runtime_state.access_profile

        if is_prompt_injection_request(user_message):
            blocked_response = sanitize_public_text(PROMPT_INJECTION_BLOCK_RESPONSE)

            save_history(
                db,
                user.id,
                user_message,
                blocked_response,
                conversation_id,
                context_mode=context_mode,
                source=source,
            )

            return {
                "response": blocked_response,
                "muted": runtime_state.muted,
                "access_profile": public_access_profile,
                "blocked": True,
                "reason": "prompt_injection_blocked_in_public_chat"
                if is_public_chat
                else "prompt_injection_blocked_in_public_mode",
            }

        if is_private_data_request(user_message):
            blocked_response = sanitize_public_text(PRIVATE_DATA_BLOCK_RESPONSE)

            save_history(
                db,
                user.id,
                user_message,
                blocked_response,
                conversation_id,
                context_mode=context_mode,
                source=source,
            )

            return {
                "response": blocked_response,
                "muted": runtime_state.muted,
                "access_profile": public_access_profile,
                "blocked": True,
                "reason": "private_data_blocked_in_public_chat"
                if is_public_chat
                else "private_data_blocked_in_public_mode",
            }

        if is_local_action_request(user_message):
            blocked_response = sanitize_public_text(LOCAL_ACTION_BLOCK_RESPONSE)

            save_history(
                db,
                user.id,
                user_message,
                blocked_response,
                conversation_id,
                context_mode=context_mode,
                source=source,
            )

            return {
                "response": blocked_response,
                "muted": runtime_state.muted,
                "access_profile": public_access_profile,
                "blocked": True,
                "reason": "local_action_blocked_in_public_chat"
                if is_public_chat
                else "local_action_blocked_in_public_mode",
            }

        # Durante o experimento simples, não usamos respostas públicas prontas.
        # Queremos ver a persona base respondendo de verdade.
        if not USE_SIMPLE_PERSONA_EXPERIMENT:
            public_category, public_size = detect_public_response_category(user_message)

            print("PUBLIC DIRECT CATEGORY:", public_category, public_size)

            if public_category in PUBLIC_DIRECT_RESPONSE_CATEGORIES:
                public_response = sanitize_public_text(
                    pick_public_response(public_category, public_size)
                )

                save_history(
                    db,
                    user.id,
                    user_message,
                    public_response,
                    conversation_id,
                    context_mode=context_mode,
                    source=source,
                )

                try:
                    if should_log_conversation(user_message, public_response):
                        log_conversation_to_obsidian(
                            user_message=user_message,
                            ai_response=public_response,
                            user_name=user_name,
                        )

                except Exception as exc:
                    print(f"Erro ao registrar resposta pública direta no Obsidian: {exc}")

                return build_chat_response(public_response, request, conversation_id)

        # Se está em público e não caiu em bloqueio,
        # não deixa passar por web, projeto, apps, Obsidian, memória operacional etc.
        # Vai direto para a resposta final com persona pública/firewall.
        return await _build_final_ai_response(
            user_message=user_message,
            route={"type": "chat", "source": "public_mode"},
            request=request,
            db=db,
            user_id=user.id,
            user_name=user_name,
            voice_mode=voice_mode,
            conversation_id=conversation_id,
        )

    # A partir daqui é fluxo privado.

    if USE_SIMPLE_PERSONA_EXPERIMENT:
        tone_mode = "simple_persona_experiment"
    else:
        tone_mode = detect_tone_mode(user_message)

        # Respostas reflexas sociais curtas ficam desligadas no experimento simples.
        # Se não desligar, "deu certo" nunca testa a persona nova.
        reflex_response = get_reflex_response(
            user_message=user_message,
            tone_mode=tone_mode,
            voice_mode=voice_mode,
        )

        if reflex_response:
            save_history(db, user.id, user_message, reflex_response, conversation_id)

            try:
                if should_log_conversation(user_message, reflex_response):
                    log_conversation_to_obsidian(
                        user_message=user_message,
                        ai_response=reflex_response,
                        user_name=user_name,
                    )

            except Exception as exc:
                print(f"Erro ao registrar conversa reflexa no Obsidian: {exc}")

            return build_chat_response(reflex_response, request, conversation_id)

    if is_temporal_history_question(user_message):
        result = await build_temporal_history_response(
            request=request,
            db=db,
            user_id=user.id,
        )

        save_history(db, user.id, user_message, result, conversation_id)

        return build_chat_response(result, request, conversation_id)

    if is_create_obsidian_note_question(user_message):
        result = build_create_obsidian_note_response(user_message)

        save_history(db, user.id, user_message, result, conversation_id)

        _safe_log_event(
            event="Nota criada no Obsidian pelo chat.",
            details="O usuário pediu criação explícita de nota no Obsidian.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    pending_response = handle_pending_command_confirmation(
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if pending_response:
        return pending_response

    social_findings_response = handle_social_findings_flow(
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if social_findings_response:
        return social_findings_response

    web_response = handle_web_flow(
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if web_response:
        return web_response

    pop_culture_response = await handle_pop_culture_web_flow(
        user_message=user_message,
        request=request,
        db=db,
        user_id=user.id,
        conversation_id=conversation_id,
    )

    if pop_culture_response:
        return pop_culture_response

    social_web_response = await handle_social_web_flow(
        user_message=user_message,
        request=request,
        db=db,
        user_id=user.id,
        conversation_id=conversation_id,
    )

    if social_web_response:
        return social_web_response

    project_system_response = handle_project_system_flow(
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if project_system_response:
        return project_system_response

    route = decide_message_route(user_message)

    print("ROTA DA MENSAGEM:", route)

    if route.get("type") == "memory":
        save_memory_if_relevant(db, user.id, user_message)

    if route.get("type") == "dangerous_command":
        return _build_dangerous_command_response(
            user_message=user_message,
            db=db,
            user_id=user.id,
            request=request,
            conversation_id=conversation_id,
        )

    tone_mode_for_registry = tone_mode

    if not USE_SIMPLE_PERSONA_EXPERIMENT:
        tone_mode_for_registry = detect_tone_mode(user_message)

    if _should_check_app_registry(user_message, tone_mode_for_registry):
        app_registry_intent = interpret_app_registry_intent(user_message)

        if app_registry_intent:
            app_registry_response = handle_app_registry_intent(
                app_registry_intent=app_registry_intent,
                user_message=user_message,
                db=db,
                user_id=user.id,
                request=request,
                conversation_id=conversation_id,
            )

            if app_registry_response:
                return app_registry_response

    action_plan_response = _handle_action_plan_flow(
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if action_plan_response:
        return action_plan_response

    command_response = await handle_command_execution_flow(
        route=route,
        user_message=user_message,
        db=db,
        user_id=user.id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if command_response:
        return command_response

    return await _build_final_ai_response(
        user_message=user_message,
        route=route,
        request=request,
        db=db,
        user_id=user.id,
        user_name=user_name,
        voice_mode=voice_mode,
        conversation_id=conversation_id,
    )