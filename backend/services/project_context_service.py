"""
Este módulo é o ponto de entrada para funcionalidades relacionadas ao contexto do projeto.

A lógica real foi movida para backend/modules/project_context/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.project_context.project_config import (
    HELIX_PROJECT_ROOT,
    KNOWN_PROJECTS,
    IGNORED_DIRS,
    IGNORED_FILE_NAMES,
    TEXT_EXTENSIONS,
    IMPORTANT_FILE_NAMES,
    MAX_FILE_READ_CHARS,
    MAX_STRUCTURE_ITEMS,
    MAX_RECENT_FILES,
    MAX_PROJECT_SEARCH_RESULTS,
    MAX_LINE_MATCHES_PER_FILE,
    MAX_SEARCH_FILE_BYTES,
    ProjectResolution,
)

from backend.modules.project_context.path_safety import (
    normalize_text,
    extract_windows_path,
    safe_resolve_path,
    is_ignored_dir,
    is_sensitive_file,
    is_text_like_file,
)

from backend.modules.project_context.project_resolver import (
    get_known_projects,
    resolve_project_reference,
)

from backend.modules.project_context.structure_scanner import (
    detect_project_technologies,
    find_important_files,
    scan_project_structure,
    build_tree_text,
    build_project_structure_response,
)

from backend.modules.project_context.file_reader import (
    find_file_in_project,
    read_project_file,
    extract_file_reference,
    build_project_file_response,
    resolve_requested_project_file,
)

from backend.modules.project_context.code_summary import (
    summarize_code_content,
)

from backend.modules.project_context.code_analyzer import (
    analyze_python_code_quality,
    analyze_generic_code_quality,
    build_project_file_analysis_response,
)

from backend.modules.project_context.text_search import (
    looks_like_code_symbol,
    extract_search_query_from_message,
    search_text_in_project,
    build_project_text_search_response,
)

from backend.modules.project_context.recent_files import (
    list_recent_project_files,
    build_recent_project_files_response,
)

from backend.modules.project_context.intent_handler import (
    interpret_project_context_intent,
    handle_project_context_intent,
)