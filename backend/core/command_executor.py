"""
Este módulo é responsável por executar comandos relacionados a aplicativos e notas do Obsidian.

A lógica real foi movida para backend/modules/commands/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.commands.command_executor import execute_command
from backend.modules.commands.obsidian_commands import (
    create_obsidian_markdown_note,
    open_obsidian_note,
)
from backend.modules.commands.app_cache import (
    normalize_app_lookup,
    load_known_apps_cache,
    find_known_app_in_cache,
)
from backend.modules.commands.app_actions import (
    open_resolved_app_from_db,
    close_resolved_app_from_db,
    open_known_app_from_cache,
    close_known_app_from_cache,
)