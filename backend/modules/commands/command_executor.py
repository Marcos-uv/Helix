from backend.modules.commands.app_actions import (
    close_app_target,
    open_app_target,
)
from backend.modules.commands.app_cache import normalize_app_lookup
from backend.modules.commands.browser_commands import (
    open_site_or_url,
    open_url_command,
)
from backend.modules.commands.obsidian_commands import (
    append_to_obsidian_note_command,
    create_obsidian_hub_command,
    create_obsidian_note_command,
    delete_obsidian_note_command,
    format_obsidian_notes_list,
    link_obsidian_notes_command,
    open_obsidian_vault,
    open_specific_obsidian_note_command,
    read_obsidian_note_command,
    rename_obsidian_note_command,
    restore_obsidian_note_command,
    search_obsidian_notes_command,
)


def execute_command(action: str, target: str):
    from backend.core.settings import get_settings
    if (str(action).startswith("obsidian") or "obsidian" in str(target).lower()) and not get_settings().obsidian_enabled:
        return "A integração com o Obsidian está pausada nas configurações."
    action = (action or "").lower().strip()
    original_target = (target or "").strip()
    target = original_target
    target_lower = target.lower()

    clean_target = normalize_app_lookup(target) or target_lower

    if not action or not target:
        return None

    if action == "open_url":
        return open_url_command(target)

    if action == "search":
        return (
            "Pesquisa genérica não é mais executada abrindo o navegador. "
            "Vou tratar isso pelo fluxo interno de web do Helix."
        )

    if action == "obsidian_note":
        return create_obsidian_note_command(target)

    if action == "obsidian_delete":
        return delete_obsidian_note_command(target)

    if action == "obsidian_list":
        return format_obsidian_notes_list()

    if action == "obsidian_open_note":
        return open_specific_obsidian_note_command(target)

    if action == "obsidian_read":
        return read_obsidian_note_command(target)

    if action == "obsidian_search":
        return search_obsidian_notes_command(target)

    if action == "obsidian_append":
        return append_to_obsidian_note_command(target)

    if action == "obsidian_restore":
        return restore_obsidian_note_command(target)

    if action == "obsidian_link":
        return link_obsidian_notes_command(target)

    if action == "obsidian_hub":
        return create_obsidian_hub_command(target)

    if action == "obsidian_rename":
        return rename_obsidian_note_command(target)

    if action == "open":
        if "obsidian" in target_lower:
            open_obsidian_vault()
            return "Abrindo Obsidian..."

        browser_result = open_site_or_url(target, clean_target, target_lower)

        if browser_result:
            return browser_result

        return open_app_target(clean_target, target_lower)

    if action == "close":
        return close_app_target(clean_target, target_lower)

    return None
