from __future__ import annotations

import logging
from numpy import source
from sqlalchemy.orm import Session

from backend.modules.obsidian.log_writer import log_conversation_to_obsidian
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.conversation_summary import should_log_conversation
from backend.modules.chat.chat_response import build_chat_response

from backend.modules.runtime.public_safety import (
    LOCAL_ACTION_BLOCK_RESPONSE,
    PRIVATE_DATA_BLOCK_RESPONSE,
    PROMPT_INJECTION_BLOCK_RESPONSE,
    is_local_action_request,
    is_private_data_request,
    is_prompt_injection_request,
)

from backend.modules.runtime.public_responses import (
    detect_public_response_category,
    pick_public_response,
)


logger = logging.getLogger(__name__)


PUBLIC_DIRECT_RESPONSE_CATEGORIES = {
    "ai_comparison",
    "alexa_siri",
    "bot_provocation",
    "praise",
    "arrogance",
    "chat_trust",
    "flirt_light",
}


def is_public_mode(runtime_state, context_mode: str, source: str | None = None) -> bool:
    return (
        runtime_state.access_profile == "public"
        or context_mode == "public_chat"
        or source == "twitch"
    )

def get_public_access_profile(
        runtime_state,
        context_mode: str,
        source: str | None = None,
) -> str:
    if context_mode == "public_chat" or source == "twitch":
        return "public"
    return runtime_state.access_profile

def build_public_block_response(
    *,
    db: Session,
    user_id: int,
    user_message: str,
    result: str,
    request,
    conversation_id: int,
    context_mode: str,
    source: str,
    access_profile: str,
    muted: bool,
    reason: str,
) -> dict:
    save_history(
        db,
        user_id,
        user_message,
        result,
        conversation_id,
        context_mode=context_mode,
        source=source,
    )

    response = build_chat_response(result, request, conversation_id)

    if isinstance(response, dict):
        response["muted"] = muted
        response["access_profile"] = access_profile
        response["blocked"] = True
        response["reason"] = reason

    return response


def handle_public_safety_block(
    *,
    db: Session,
    user_id: int,
    user_message: str,
    request,
    conversation_id: int,
    context_mode: str,
    source: str,
    access_profile: str,
    muted: bool,
) -> dict | None:
    is_public_chat = context_mode == "public_chat"

    if is_prompt_injection_request(user_message):
        return build_public_block_response(
            db=db,
            user_id=user_id,
            user_message=user_message,
            result=PROMPT_INJECTION_BLOCK_RESPONSE,
            request=request,
            conversation_id=conversation_id,
            context_mode=context_mode,
            source=source,
            access_profile=access_profile,
            muted=muted,
            reason="prompt_injection_blocked_in_public_chat"
            if is_public_chat
            else "prompt_injection_blocked_in_public_mode",
        )

    if is_private_data_request(user_message):
        return build_public_block_response(
            db=db,
            user_id=user_id,
            user_message=user_message,
            result=PRIVATE_DATA_BLOCK_RESPONSE,
            request=request,
            conversation_id=conversation_id,
            context_mode=context_mode,
            source=source,
            access_profile=access_profile,
            muted=muted,
            reason="private_data_blocked_in_public_chat"
            if is_public_chat
            else "private_data_blocked_in_public_mode",
        )

    if is_local_action_request(user_message):
        return build_public_block_response(
            db=db,
            user_id=user_id,
            user_message=user_message,
            result=LOCAL_ACTION_BLOCK_RESPONSE,
            request=request,
            conversation_id=conversation_id,
            context_mode=context_mode,
            source=source,
            access_profile=access_profile,
            muted=muted,
            reason="local_action_blocked_in_public_chat"
            if is_public_chat
            else "local_action_blocked_in_public_mode",
        )

    return None


def handle_public_direct_response(
    *,
    db: Session,
    user_id: int,
    user_message: str,
    user_name: str,
    request,
    conversation_id: int,
    context_mode: str,
    source: str,
) -> dict | None:
    public_category, public_size = detect_public_response_category(user_message)

    logger.debug(
        "Categoria da resposta pública direta: %s (tamanho=%s)",
        public_category,
        public_size,
    )

    if public_category not in PUBLIC_DIRECT_RESPONSE_CATEGORIES:
        return None

    public_response = pick_public_response(public_category, public_size)

    save_history(
        db,
        user_id,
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
        logger.warning("Erro ao registrar resposta pública no Obsidian: %s", exc)

    return build_chat_response(public_response, request, conversation_id)
