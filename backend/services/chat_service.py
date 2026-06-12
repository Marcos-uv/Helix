"""
Este módulo é o ponto de entrada para a lógica de chat. Ele importa e reexporta as funções relevantes dos módulos internos de chat, como chat_response, chat_request_utils, chat_history, temporal_history, obsidian_context, conversation_summary, command_router, command_flow, command_execution_flow, obsidian_note_intent, gitignore_intent, dev_environment_intent, app_registry_intent, action_plan, social_findings_flow, social_web_flow, web_flow e project_system_flow.

A lógica real foi movida para backend/modules/chat/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.chat.chat_response import (
    build_chat_response,
)

from backend.modules.chat.chat_request_utils import (
    get_request_user_name as _get_request_user_name,
    get_voice_mode as _get_voice_mode,
    get_selected_provider as _get_selected_provider,
)

from backend.modules.chat.chat_history import (
    MAX_HISTORY,
    history_to_messages as _history_to_messages,
    load_recent_history as _load_recent_history,
    save_history as _save_history,
)

from backend.modules.chat.temporal_history import (
    is_temporal_history_question,
    get_temporal_period_from_message,
    load_history_between_dates as _load_history_between_dates,
    build_temporal_history_response,
)

from backend.modules.chat.obsidian_context import (
    build_memory_context as _build_memory_context,
    extract_obsidian_search_terms,
    build_obsidian_context as _build_obsidian_context,
    build_obsidian_context_debug,
)

from backend.modules.chat.conversation_summary import (
    save_conversation_summary as _save_conversation_summary,
    should_log_conversation,
)

from backend.modules.chat.command_router import (
    is_confirmation_message,
    force_command_route,
    fallback_command_interpreter,
    decide_message_route,
)

from backend.modules.chat.command_flow import (
    PENDING_COMMANDS,
    handle_pending_command_confirmation,
    register_pending_command,
    clear_pending_command,
    get_pending_command,
)

from backend.modules.chat.command_execution_flow import (
    handle_command_execution_flow,
)

from backend.modules.chat.obsidian_note_intent import (
    is_create_obsidian_note_question,
    extract_obsidian_note_data,
    build_create_obsidian_note_response,
)

from backend.modules.chat.gitignore_intent import (
    is_create_gitignore_question,
    extract_project_path_from_gitignore_message,
    should_overwrite_gitignore,
    build_create_gitignore_response,
)

from backend.modules.chat.dev_environment_intent import (
    should_save_dev_environment_report,
    is_dev_environment_question,
    build_dev_environment_response,
)

from backend.modules.chat.app_registry_intent import (
    normalize_intent_text as _normalize_intent_text,
    interpret_app_registry_intent,
    build_known_apps_response,
    build_find_known_app_response,
    handle_app_registry_intent,
)

from backend.modules.chat.action_plan import (
    build_simple_action_plan,
    execute_action_plan,
)

from backend.modules.chat.social_findings_flow import (
    handle_social_findings_flow,
)

from backend.modules.chat.social_web_flow import (
    should_force_new_social_research,
    handle_pop_culture_web_flow,
    handle_social_web_flow,
)

from backend.modules.chat.web_flow import (
    handle_web_advisor_flow,
    handle_web_access_flow,
    handle_web_flow,
)

from backend.modules.chat.project_system_flow import (
    handle_project_context_flow,
    handle_dashboard_flow,
    handle_storage_flow,
    handle_pc_checkup_flow,
    handle_gitignore_flow,
    handle_dev_environment_flow,
    handle_project_system_flow,
)

from backend.modules.chat.chat_orchestrator import (
    process_chat_logic,
)