from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from backend.modules.commands.obsidian_commands import (
    create_obsidian_markdown_note,
    open_obsidian_note,
)
from backend.core.memory_service import load_relevant_memories
from backend.modules.chat.chat_history import load_recent_history
from backend.modules.chat.chat_request_utils import get_selected_provider
from backend.modules.chat.obsidian_context import build_memory_context
from backend.persona.helix_prompt import HELIX_SYSTEM_PROMPT as SYSTEM_PROMPT
from backend.repertoire.helix_repertoire import build_repertoire_context


async def save_conversation_summary(
    request,
    db: Session,
    user_id: int,
) -> str:
    recent_history = load_recent_history(
        db,
        user_id,
        conversation_id=getattr(request, "conversation_id", None),
    )

    memories = load_relevant_memories(db, user_id)
    memory_context = build_memory_context(memories)

    summary_system_content = (
        SYSTEM_PROMPT
        + "\n\n"
        + build_repertoire_context()
        + memory_context
        + "\n\n"
        "Tarefa atual: gere um resumo útil da conversa recente para ser salvo no Obsidian. "
        "Organize decisões, problemas resolvidos, pendências e próximos passos. "
        "Não responda como conversa normal. Produza um resumo claro, direto e útil."
    )

    messages = [
        {
            "role": "system",
            "content": summary_system_content,
        },
        *recent_history,
        {
            "role": "user",
            "content": request.message,
        },
    ]

    provider = get_selected_provider(request)

    summary = await provider.generate(
        messages,
        model=request.model,
        temperature=0.2,
        top_p=0.9,
        num_predict=request.num_predict,
    )

    now = datetime.now()
    title = f"Resumo Helix {now:%Y-%m-%d %H-%M}"
    markdown = f"# {title}\n\n{summary.strip()}\n"

    note_path = create_obsidian_markdown_note(title, markdown)
    open_obsidian_note(note_path)

    return f"Resumo salvo no Obsidian: {note_path.name}"


def should_log_conversation(user_message: str, ai_response: str) -> bool:
    text = f"{user_message} {ai_response}".lower().strip()

    if not text:
        return False

    important_keywords = [
        "helix",
        "projeto",
        "progresso",
        "próximo passo",
        "proximos passos",
        "próximos passos",
        "decisão",
        "decidido",
        "erro",
        "bug",
        "problema",
        "corrigir",
        "backend",
        "frontend",
        "postgres",
        "postgresql",
        "obsidian",
        "memória",
        "memoria",
        "comando",
        "arquitetura",
        "dashboard",
        "sistema",
        "organizar",
        "otimizar",
    ]

    if any(keyword in text for keyword in important_keywords):
        return True

    if len(user_message) >= 120:
        return True

    if len(ai_response) >= 500:
        return True

    return False