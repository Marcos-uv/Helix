"""
Este módulo é o ponto de entrada para todas as interações relacionadas ao Obsidian.
Ele reexporta funções e classes dos submódulos para facilitar os imports em outras partes do backend.

A lógica real foi movida para backend/modules/obsidian/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.obsidian.obsidian_config import (
    OBSIDIAN_VAULT_PATH,
    HELIX_BRAIN_DIR,
    HELIX_LOGS_DIR,
    BRAIN_FOLDERS,
    LOGS_FOLDERS,
    ensure_obsidian_structure,
)

from backend.modules.obsidian.file_utils import (
    sanitize_filename,
    append_to_file,
    write_file_if_missing,
    read_text_file,
)

from backend.modules.obsidian.note_templates import (
    generate_note_title,
    build_yaml,
    build_related_section,
    create_or_update_note,
    append_index_link,
)

from backend.modules.obsidian.memory_notes import (
    save_decision_note,
    save_system_rule_note,
    save_memory_to_obsidian,
)

from backend.modules.obsidian.log_writer import (
    log_command_to_obsidian,
    log_error_to_obsidian,
    log_event_to_obsidian,
    log_conversation_to_obsidian,
)

from backend.modules.obsidian.note_search import (
    calculate_note_score,
    search_obsidian_notes,
    read_obsidian_note_by_path,
)

from backend.modules.obsidian.note_organizer import (
    is_inside_managed_folder,
    suggest_note_destination,
    scan_loose_obsidian_notes,
    move_obsidian_note,
)

from backend.modules.obsidian.duplicate_finder import (
    normalize_note_text,
    calculate_text_similarity,
    calculate_title_similarity,
    find_possible_duplicate_notes,
)

from backend.modules.obsidian.trash_service import (
    move_note_to_trash,
)