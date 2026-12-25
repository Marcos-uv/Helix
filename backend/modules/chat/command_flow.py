from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.commands.command_executor import execute_command
from backend.modules.obsidian.log_writer import log_command_to_obsidian
from backend.modules.chat.action_plan import execute_action_plan
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.modules.chat.command_router import is_confirmation_message


PENDING_COMMANDS = {}


def handle_pending_command_confirmation(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if not is_confirmation_message(user_message):
        return None

    pending = PENDING_COMMANDS.get(user_id)

    if not pending:
        result = "Não há nenhum comando pendente para confirmar."

        save_history(
            db=db,
            user_id=user_id,
            user_message=user_message,
            ai_response=result,
            conversation_id=conversation_id,
        )

        return build_chat_response(result, request, conversation_id)

    action = pending["action"]
    target = pending["target"]
    original_message = pending["user_message"]

    if action == "action_plan":
        result = execute_action_plan(
            plan=target,
            user_message=original_message,
            user_name=user_name,
            confirmed=True,
        )
    else:
        result = execute_command(action, target)

    PENDING_COMMANDS.pop(user_id, None)

    if not result:
        result = "Tentei executar o comando confirmado, mas ele não retornou resultado."

    try:
        log_command_to_obsidian(
            user_message=f"{original_message} | confirmação: {user_message}",
            action=action,
            target=target,
            result=result,
            user_name=user_name,
        )

    except Exception as exc:
        print(f"Erro ao registrar comando confirmado no Obsidian: {exc}")

    save_history(
        db=db,
        user_id=user_id,
        user_message=user_message,
        ai_response=result,
        conversation_id=conversation_id,
    )

    return build_chat_response(result, request, conversation_id)


def register_pending_command(
    user_id: int,
    action: str,
    target,
    user_message: str,
) -> None:
    PENDING_COMMANDS[user_id] = {
        "action": action,
        "target": target,
        "user_message": user_message,
    }


def clear_pending_command(user_id: int) -> None:
    PENDING_COMMANDS.pop(user_id, None)


def get_pending_command(user_id: int):
    return PENDING_COMMANDS.get(user_id)