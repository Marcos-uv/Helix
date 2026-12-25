from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from backend.modules.commands.command_executor import execute_command
from backend.core.command_interpreter import interpret_command
from backend.core.command_safety import (
    check_command_safety,
    build_confirmation_message,
)
from backend.modules.obsidian.log_writer import log_command_to_obsidian
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.modules.chat.command_flow import register_pending_command
from backend.modules.chat.command_router import fallback_command_interpreter
from backend.modules.chat.conversation_summary import save_conversation_summary


logger = logging.getLogger(__name__)


async def handle_command_execution_flow(
    route: dict,
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    command_data = None

    if route.get("type") in ["command", "complex_command"]:
        local_command = route.get("local_command")

        if local_command:
            command_data = local_command
        else:
            command_data = await interpret_command(user_message)

            fallback_data = fallback_command_interpreter(user_message)

            if fallback_data:
                command_data = fallback_data

        logger.debug("Comando interpretado: %s", command_data)

    if not (
        route.get("type") in ["command", "complex_command"]
        and command_data
        and command_data.get("action")
        and command_data.get("target")
    ):
        return None

    action = command_data["action"]
    target = command_data["target"]

    if action == "obsidian_summary":
        result = await save_conversation_summary(request, db, user_id)

        try:
            log_command_to_obsidian(
                user_message=user_message,
                action=action,
                target=target,
                result=result,
                user_name=user_name,
            )

        except Exception as exc:
            logger.warning("Erro ao registrar comando no Obsidian: %s", exc)

        save_history(db, user_id, user_message, result, conversation_id)

        return build_chat_response(result, request, conversation_id)

    safety = check_command_safety(action, target)

    if safety["requires_confirmation"]:
        register_pending_command(
            user_id=user_id,
            action=action,
            target=target,
            user_message=user_message,
        )

        result = (
            build_confirmation_message(action, target, safety)
            + "\n\nSe quiser executar mesmo assim, responda: `confirmar`."
        )

        try:
            log_command_to_obsidian(
                user_message=user_message,
                action=action,
                target=target,
                result="Comando aguardando confirmação.",
                user_name=user_name,
            )

        except Exception as exc:
            logger.warning("Erro ao registrar comando pendente no Obsidian: %s", exc)

        save_history(db, user_id, user_message, result, conversation_id)

        return build_chat_response(result, request, conversation_id)

    if not safety["allowed"]:
        result = f"Comando bloqueado por segurança: {safety['reason']}"

        save_history(db, user_id, user_message, result, conversation_id)

        return build_chat_response(result, request, conversation_id)

    result = execute_command(action, target)

    if result:
        try:
            log_command_to_obsidian(
                user_message=user_message,
                action=action,
                target=target,
                result=result,
                user_name=user_name,
            )

        except Exception as exc:
            logger.warning("Erro ao registrar comando no Obsidian: %s", exc)

        save_history(db, user_id, user_message, result, conversation_id)

        return build_chat_response(result, request, conversation_id)

    logger.warning("Comando detectado, mas falhou; usando IA como fallback")

    return None
