from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.obsidian.log_writer import log_event_to_obsidian
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.modules.web_access.intent_handler import handle_web_access_intent
from backend.services.web_advisor_service import build_web_project_advisor_response


def _safe_log_web_event(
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
        print(f"Erro ao registrar evento web no Obsidian: {exc}")


def handle_web_advisor_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    web_advisor_result = build_web_project_advisor_response(user_message)

    if not web_advisor_result:
        return None

    save_history(db, user_id, user_message, web_advisor_result, conversation_id)

    _safe_log_web_event(
        event="Web Advisor consultado pelo chat.",
        details="O usuário pediu pesquisa web com opinião aplicada ao projeto Helix.",
        user_name=user_name,
    )

    return build_chat_response(web_advisor_result, request, conversation_id)


def handle_web_access_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    web_access_result = handle_web_access_intent(user_message)

    if not web_access_result:
        return None

    save_history(db, user_id, user_message, web_access_result, conversation_id)

    _safe_log_web_event(
        event="Acesso web consultado pelo chat.",
        details="O usuário pediu leitura/resumo de página ou URL.",
        user_name=user_name,
    )

    return build_chat_response(web_access_result, request, conversation_id)


def handle_web_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    web_advisor_response = handle_web_advisor_flow(
        user_message=user_message,
        db=db,
        user_id=user_id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )

    if web_advisor_response:
        return web_advisor_response

    return handle_web_access_flow(
        user_message=user_message,
        db=db,
        user_id=user_id,
        user_name=user_name,
        request=request,
        conversation_id=conversation_id,
    )