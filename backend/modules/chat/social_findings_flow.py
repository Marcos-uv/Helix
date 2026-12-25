from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.obsidian.log_writer import log_event_to_obsidian
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.services.social_findings_service import (
    is_list_social_findings_question,
    build_recent_social_findings_response,
    is_use_saved_social_finding_question,
    build_use_saved_social_finding_response,
    extract_social_finding_category,
    is_mark_social_finding_useful_question,
    build_mark_social_finding_useful_response,
    is_disable_social_finding_reuse_question,
    is_enable_social_finding_reuse_question,
    build_set_social_finding_reuse_response,
)


def _safe_log_social_event(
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
        print(f"Erro ao registrar evento social no Obsidian: {exc}")


def handle_social_findings_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if is_list_social_findings_question(user_message):
        result = build_recent_social_findings_response(db, limit=10)

        save_history(db, user_id, user_message, result, conversation_id)

        _safe_log_social_event(
            event="Repertório social consultado pelo chat.",
            details="O usuário pediu para listar achados/repertório social salvo.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    if is_use_saved_social_finding_question(user_message):
        category = extract_social_finding_category(user_message)
        result = build_use_saved_social_finding_response(db, category=category)

        save_history(db, user_id, user_message, result, conversation_id)

        _safe_log_social_event(
            event="Achado social reutilizado pelo chat.",
            details="O usuário pediu para usar um achado social salvo como assunto.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    if is_mark_social_finding_useful_question(user_message):
        result = build_mark_social_finding_useful_response(db, user_message)

        save_history(db, user_id, user_message, result, conversation_id)

        _safe_log_social_event(
            event="Achado social marcado como útil pelo chat.",
            details="O usuário marcou um achado social salvo como útil.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    if is_disable_social_finding_reuse_question(user_message):
        result = build_set_social_finding_reuse_response(
            db=db,
            message=user_message,
            should_reuse=False,
        )

        save_history(db, user_id, user_message, result, conversation_id)

        _safe_log_social_event(
            event="Achado social desativado para reutilização pelo chat.",
            details="O usuário pediu para não reutilizar um achado social salvo.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    if is_enable_social_finding_reuse_question(user_message):
        result = build_set_social_finding_reuse_response(
            db=db,
            message=user_message,
            should_reuse=True,
        )

        save_history(db, user_id, user_message, result, conversation_id)

        _safe_log_social_event(
            event="Achado social reativado para reutilização pelo chat.",
            details="O usuário pediu para voltar a reutilizar um achado social salvo.",
            user_name=user_name,
        )

        return build_chat_response(result, request, conversation_id)

    return None