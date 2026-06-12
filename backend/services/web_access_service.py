"""
Este módulo é o ponto de entrada para funcionalidades relacionadas a acesso web, como buscar páginas, extrair texto, resumir conteúdo e realizar pesquisas. Ele importa as principais funções e classes de submódulos organizados por responsabilidade, como configuração, modelos de dados, limpeza de texto, segurança de URLs, extração de HTML, construção de resumos e respostas, e manipulação de intenções.

A lógica real foi movida para backend/modules/web_access/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.web_access.web_config import (
    REQUEST_TIMEOUT_SECONDS,
    SEARCH_TIMEOUT_SECONDS,
    MAX_PAGE_BYTES,
    MAX_EXTRACTED_CHARS,
    MAX_SEARCH_RESULTS,
    ALLOWED_DOMAINS,
    BLOCKED_EXTENSIONS,
    SENSITIVE_KEYWORDS,
    NOISY_PHRASES,
    MENU_KEYWORDS,
    PRACTICAL_SUMMARY_KEYWORDS,
    TECHNICAL_NOISE_KEYWORDS,
    SEARCH_RESULT_BLOCKED_DOMAINS,
    OFFICIAL_SOURCE_MAP,
)

from backend.modules.web_access.web_models import (
    WebFetchResult,
    WebSearchResult,
)

from backend.modules.web_access.text_cleaner import (
    clean_heading,
    clean_block,
    is_noise_line,
    looks_like_menu_dump,
    is_useful_block,
    dedupe_blocks,
)

from backend.modules.web_access.url_safety import (
    normalize_domain,
    get_domain,
    is_domain_allowed,
    classify_url_risk,
    extract_url_from_message,
)

from backend.modules.web_access.html_extractors import (
    TextExtractor as _TextExtractor,
)

from backend.modules.web_access.search_parser import (
    DuckDuckGoHTMLSearchParser,
)

from backend.modules.web_access.page_fetcher import (
    fetch_page_text,
)

from backend.modules.web_access.summary_builder import (
    score_block,
    score_practical_summary_block,
    build_simple_summary,
    build_practical_summary,
    build_usefulness_notes,
)

from backend.modules.web_access.search_engine import (
    fetch_web_search_results,
)

from backend.modules.web_access.search_ranker import (
    get_expected_official_domains,
    score_search_result_for_summary,
    web_search_result_to_dict,
    rank_web_search_results,
    get_source_type,
)

from backend.modules.web_access.response_builder import (
    build_helix_application_notes,
    build_web_page_response,
    build_web_search_response,
    build_search_and_summary_response,
    build_technical_web_answer,
)

from backend.modules.web_access.payload_builder import (
    build_search_summary_payload,
    build_technical_web_answer_payload,
)

from backend.modules.web_access.intent_handler import (
    is_web_search_intent,
    clean_search_query,
    extract_search_query,
    wants_search_and_summary,
    wants_technical_answer,
    infer_web_mode_from_message,
    handle_web_chat_intent,
    handle_web_access_intent,
)