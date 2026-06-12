from __future__ import annotations

from sqlalchemy.orm import Session

from backend.core.obsidian_service import log_event_to_obsidian
from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.modules.chat.dev_environment_intent import (
    build_dev_environment_response,
    is_dev_environment_question,
    should_save_dev_environment_report,
)
from backend.modules.chat.gitignore_intent import (
    build_create_gitignore_response,
    is_create_gitignore_question,
)
from backend.services.dashboard_service import (
    build_dashboard_update_response,
    is_dashboard_update_question,
)
from backend.services.pc_checkup_service import (
    build_automatic_checkup_response,
    is_automatic_checkup_question,
)
from backend.services.project_context_service import handle_project_context_intent
from backend.services.storage_service import (
    build_full_storage_audit_response,
    build_specific_folder_audit_response,
    build_storage_scan_response,
    extract_folder_path_from_message,
    is_full_storage_audit_question,
    is_specific_folder_audit_question,
    is_storage_cleanup_question,
)


def _safe_log_project_system_event(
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
        print(f"Erro ao registrar evento de projeto/sistema no Obsidian: {exc}")


def _finish_project_system_response(
    result: str,
    user_message: str,
    db: Session,
    user_id: int,
    request=None,
    conversation_id: int | None = None,
) -> dict:
    save_history(
        db=db,
        user_id=user_id,
        user_message=user_message,
        ai_response=result,
        conversation_id=conversation_id,
    )

    return build_chat_response(result, request, conversation_id)


def handle_project_context_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    result = handle_project_context_intent(user_message)

    if not result:
        return None

    _safe_log_project_system_event(
        event="Contexto de projeto consultado pelo chat.",
        details="O usuário pediu análise/leitura/contexto de projeto.",
        user_name=user_name,
    )

    return _finish_project_system_response(
        result=result,
        user_message=user_message,
        db=db,
        user_id=user_id,
        request=request,
        conversation_id=conversation_id,
    )


def handle_dashboard_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if not is_dashboard_update_question(user_message):
        return None

    result = build_dashboard_update_response()

    _safe_log_project_system_event(
        event="Dashboard do Helix atualizado pelo chat.",
        details="O usuário pediu atualização/consulta do dashboard.",
        user_name=user_name,
    )

    return _finish_project_system_response(
        result=result,
        user_message=user_message,
        db=db,
        user_id=user_id,
        request=request,
        conversation_id=conversation_id,
    )


def handle_storage_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if is_specific_folder_audit_question(user_message):
        folder_path = extract_folder_path_from_message(user_message)
        result = build_specific_folder_audit_response(folder_path)

        _safe_log_project_system_event(
            event="Auditoria de pasta específica consultada pelo chat.",
            details=f"O usuário pediu auditoria de pasta. Caminho detectado: {folder_path}",
            user_name=user_name,
        )

        return _finish_project_system_response(
            result=result,
            user_message=user_message,
            db=db,
            user_id=user_id,
            request=request,
            conversation_id=conversation_id,
        )

    if is_full_storage_audit_question(user_message):
        result = build_full_storage_audit_response()

        _safe_log_project_system_event(
            event="Auditoria completa de armazenamento consultada pelo chat.",
            details="O usuário pediu auditoria completa do armazenamento.",
            user_name=user_name,
        )

        return _finish_project_system_response(
            result=result,
            user_message=user_message,
            db=db,
            user_id=user_id,
            request=request,
            conversation_id=conversation_id,
        )

    if is_storage_cleanup_question(user_message):
        result = build_storage_scan_response()

        _safe_log_project_system_event(
            event="Scanner de armazenamento consultado pelo chat.",
            details="O usuário pediu análise/limpeza de armazenamento.",
            user_name=user_name,
        )

        return _finish_project_system_response(
            result=result,
            user_message=user_message,
            db=db,
            user_id=user_id,
            request=request,
            conversation_id=conversation_id,
        )

    return None


def handle_pc_checkup_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if not is_automatic_checkup_question(user_message):
        return None

    result = build_automatic_checkup_response()

    _safe_log_project_system_event(
        event="Checkup automático do PC consultado pelo chat.",
        details="O usuário pediu diagnóstico/checkup do PC.",
        user_name=user_name,
    )

    return _finish_project_system_response(
        result=result,
        user_message=user_message,
        db=db,
        user_id=user_id,
        request=request,
        conversation_id=conversation_id,
    )


def handle_gitignore_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if not is_create_gitignore_question(user_message):
        return None

    result = build_create_gitignore_response(user_message)

    _safe_log_project_system_event(
        event=".gitignore solicitado pelo chat.",
        details="O usuário pediu criação/geração de arquivo .gitignore.",
        user_name=user_name,
    )

    return _finish_project_system_response(
        result=result,
        user_message=user_message,
        db=db,
        user_id=user_id,
        request=request,
        conversation_id=conversation_id,
    )


def handle_dev_environment_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    if not is_dev_environment_question(user_message):
        return None

    save_to_obsidian = should_save_dev_environment_report(user_message)
    result = build_dev_environment_response(save_to_obsidian=save_to_obsidian)

    _safe_log_project_system_event(
        event="Ambiente de desenvolvimento consultado pelo chat.",
        details="O usuário pediu análise do ambiente de desenvolvimento.",
        user_name=user_name,
    )

    return _finish_project_system_response(
        result=result,
        user_message=user_message,
        db=db,
        user_id=user_id,
        request=request,
        conversation_id=conversation_id,
    )


def handle_project_system_flow(
    user_message: str,
    db: Session,
    user_id: int,
    user_name: str,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    flows = [
        handle_project_context_flow,
        handle_dashboard_flow,
        handle_storage_flow,
        handle_pc_checkup_flow,
        handle_gitignore_flow,
        handle_dev_environment_flow,
    ]

    for flow in flows:
        response = flow(
            user_message=user_message,
            db=db,
            user_id=user_id,
            user_name=user_name,
            request=request,
            conversation_id=conversation_id,
        )

        if response:
            return response

    return None