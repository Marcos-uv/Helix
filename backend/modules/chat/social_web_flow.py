from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.modules.chat.chat_request_utils import get_selected_provider
from backend.services.social_response_service import sanitize_helix_response
from backend.modules.web_access.intent_handler import handle_web_access_intent

from backend.persona.helix_prompt import HELIX_SYSTEM_PROMPT as SYSTEM_PROMPT
from backend.repertoire.helix_repertoire import build_repertoire_context

from backend.services.pop_culture_service import (
    build_pop_culture_context,
    should_use_web_for_pop_culture,
    build_pop_culture_web_query,
    build_pop_culture_web_result_context,
)

from backend.services.social_web_service import (
    is_social_web_question,
    classify_social_web_topic,
    build_social_web_query,
    build_social_web_result_context,
)

from backend.services.social_findings_service import (
    save_social_web_finding,
    find_reusable_social_finding_for_message,
    clean_saved_social_response,
    register_social_finding_reuse,
    decide_social_finding_strategy,
)


def should_force_new_social_research(message: str) -> bool:
    """
    Detecta quando o usuário quer forçar uma pesquisa nova,
    ignorando achados sociais já salvos.
    """
    text = (message or "").lower().strip()

    keywords = [
        "pesquisa algo novo",
        "pesquise algo novo",
        "quero algo novo",
        "assunto novo",
        "novidade nova",
        "não usa salvo",
        "nao usa salvo",
        "não reutiliza",
        "nao reutiliza",
        "não reaproveita",
        "nao reaproveita",
        "ignora os salvos",
        "ignorar os salvos",
        "sem usar repertório salvo",
        "sem usar repertorio salvo",
        "busca na web de novo",
        "pesquisa na web de novo",
        "procura coisa nova",
        "me puxa algo novo",
        "me puxa um assunto novo",
    ]

    return any(keyword in text for keyword in keywords)


async def handle_pop_culture_web_flow(
    user_message: str,
    request,
    db: Session,
    user_id: int,
    conversation_id: int | None = None,
) -> dict | None:
    if not should_use_web_for_pop_culture(user_message):
        return None

    pop_web_query = build_pop_culture_web_query(user_message)
    pop_web_result = handle_web_access_intent(pop_web_query)

    if not pop_web_result:
        return None

    provider = get_selected_provider(request)

    pop_context = build_pop_culture_web_result_context(
        user_message=user_message,
        web_result=pop_web_result,
    )

    messages = [
        {
            "role": "system",
            "content": (
                SYSTEM_PROMPT
                + "\n\n"
                + build_repertoire_context(mode="video")
                + "\n\n"
                + build_pop_culture_context(user_message)
            ),
        },
        {
            "role": "user",
            "content": pop_context,
        },
    ]

    result = await provider.generate(
        messages,
        model=request.model,
        temperature=0.3,
        top_p=request.top_p,
        num_predict=min(request.num_predict, 700),
    )

    result = sanitize_helix_response(result.strip())

    save_history(db, user_id, user_message, result, conversation_id)

    return build_chat_response(result, request, conversation_id)

def is_explicit_social_web_request(message: str) -> bool:
    text = (message or "").lower().strip()

    triggers = [
        "me puxa um assunto",
        "puxa um assunto",
        "puxe um assunto",
        "me traz um assunto",
        "me traga um assunto",
        "me fala uma novidade",
        "me fale uma novidade",
        "pesquisa algo",
        "pesquise algo",
        "procura algo",
        "procure algo",
        "pesquisa sobre",
        "pesquise sobre",
        "procura sobre",
        "procure sobre",
        "o que está em alta",
        "o que esta em alta",
        "o que tá em alta",
        "o que ta em alta",
        "novidades sobre",
        "notícias sobre",
        "noticias sobre",
        "algo recente sobre",
        "coisas recentes sobre",
        "me atualiza sobre",
        "me atualize sobre",
    ]

    return any(trigger in text for trigger in triggers)

async def handle_social_web_flow(
    user_message: str,
    request,
    db: Session,
    user_id: int,
    conversation_id: int | None = None,
) -> dict | None:
    
    if not is_explicit_social_web_request(user_message):
        return None

    if not is_social_web_question(user_message):
        return None

    force_new = should_force_new_social_research(user_message)

    if not force_new:
        reusable = find_reusable_social_finding_for_message(
            db=db,
            message=user_message,
        )

        if reusable:
            result = clean_saved_social_response(reusable.get("response") or "")

            register_social_finding_reuse(
                db=db,
                finding_id=reusable.get("id"),
            )

            save_history(db, user_id, user_message, result, conversation_id)

            return build_chat_response(result, request, conversation_id)

    if force_new:
        strategy = {
            "should_save": True,
            "reason": "Pesquisa nova forçada pelo usuário.",
        }
    else:
        strategy = decide_social_finding_strategy(
            db=db,
            message=user_message,
        )

    topic = classify_social_web_topic(user_message)
    query = build_social_web_query(user_message, topic=topic)
    web_result = handle_web_access_intent(query)

    if not web_result:
        return None

    provider = get_selected_provider(request)

    social_context = build_social_web_result_context(
        user_message=user_message,
        topic=topic,
        web_result=web_result,
    )

    messages = [
        {
            "role": "system",
            "content": (
                SYSTEM_PROMPT
                + "\n\n"
                + build_repertoire_context(mode="social")
            ),
        },
        {
            "role": "user",
            "content": social_context,
        },
    ]

    result = await provider.generate(
        messages,
        model=request.model,
        temperature=0.45,
        top_p=request.top_p,
        num_predict=min(request.num_predict, 700),
    )

    result = sanitize_helix_response(result.strip())

    should_save = strategy.get("should_save", True)

    if should_save:
        save_social_web_finding(
            db=db,
            user_message=user_message,
            category=topic,
            query=query,
            web_result=web_result,
            response=result,
        )

    save_history(db, user_id, user_message, result, conversation_id)

    return build_chat_response(result, request, conversation_id)