from __future__ import annotations

import re
from typing import Any

from backend.modules.project_context.code_analyzer import (
    build_project_file_analysis_response,
)
from backend.modules.project_context.file_reader import (
    build_project_file_response,
    extract_file_reference,
)
from backend.modules.project_context.path_safety import (
    extract_windows_path,
    normalize_text,
)
from backend.modules.project_context.recent_files import (
    build_recent_project_files_response,
)
from backend.modules.project_context.structure_scanner import (
    build_project_structure_response,
)
from backend.modules.project_context.text_search import (
    build_project_text_search_response,
    extract_search_query_from_message,
    looks_like_code_symbol,
)


def interpret_project_context_intent(message: str) -> dict[str, Any] | None:
    text = normalize_text(message)

    search_words = [
        "procure",
        "procurar",
        "busque",
        "buscar",
        "encontre",
        "encontrar",
        "liste",
        "lista",
        "listar",
        "quais arquivos",
        "onde está",
        "onde esta",
        "onde fica",
        "aparece",
        "usam",
        "usa",
        "tenha",
        "tenham",
        "contém",
        "contem",
    ]

    code_context_words = [
        "código",
        "codigo",
        "arquivo",
        "arquivos",
        "projeto",
        "backend",
        "frontend",
        "função",
        "funcao",
        "classe",
        "variável",
        "variavel",
        "string",
        "trecho",
    ]

    has_search_signal = any(word in text for word in search_words)
    has_code_context = any(word in text for word in code_context_words)
    extracted_query = extract_search_query_from_message(message)

    if has_search_signal and (
        has_code_context
        or extracted_query
        or looks_like_code_symbol(message)
    ):
        return {
            "intent": "search_project_text",
            "confidence": 0.95,
            "query": extracted_query,
        }

    opinion_words = [
        "opinião",
        "opiniao",
        "avalia",
        "avaliar",
        "analise crítica",
        "analise critica",
        "o que acha",
        "o que você acha",
        "o que voce acha",
        "está bom",
        "esta bom",
        "ficou bom",
        "vale a pena",
        "melhorias",
        "melhorar",
        "refatorar",
        "refatoração",
        "refatoracao",
    ]

    if ("main.py" in text or re.search(r"\bmain\b", text)) and any(
        word in text for word in opinion_words
    ):
        return {
            "intent": "analyze_project_file",
            "confidence": 0.95,
            "file_ref": "main.py",
        }

    if "main.py" in text or re.search(r"\bmain\b", text):
        return {
            "intent": "read_project_file",
            "confidence": 0.95,
            "file_ref": "main.py",
        }

    project_words = [
        "projeto",
        "helix",
        "sua pasta",
        "seu código",
        "seu codigo",
        "seu main",
        "main",
        "main.py",
        "backend",
        "frontend",
        "estrutura",
        "arquivos recentes",
        "pasta",
    ]

    action_words = [
        "olha",
        "olhar",
        "analisa",
        "analisar",
        "verifica",
        "verificar",
        "mostra",
        "mostrar",
        "lista",
        "listar",
        "o que tem",
        "como está",
        "como esta",
        "leia",
        "ler",
        "abre",
    ]

    has_project_signal = any(word in text for word in project_words) or extract_windows_path(
        message
    )
    has_action_signal = any(word in text for word in action_words)

    if not has_project_signal or not has_action_signal:
        return None

    if (
        "arquivos recentes" in text
        or "mudaram recentemente" in text
        or "alterados recentemente" in text
    ):
        return {
            "intent": "recent_project_files",
            "confidence": 0.9,
        }

    if any(word in text for word in opinion_words):
        return {
            "intent": "analyze_project_file",
            "confidence": 0.9,
            "file_ref": extract_file_reference(message),
        }

    if "main" in text or re.search(r"\b[\w\-/\\]+\.\w+\b", text):
        return {
            "intent": "read_project_file",
            "confidence": 0.9,
            "file_ref": extract_file_reference(message),
        }

    if (
        "estrutura" in text
        or "árvore" in text
        or "arvore" in text
        or "o que tem" in text
    ):
        return {
            "intent": "project_structure",
            "confidence": 0.9,
        }

    if (
        "olha" in text
        or "analisa" in text
        or "verifica" in text
        or "como está" in text
        or "como esta" in text
    ):
        return {
            "intent": "project_structure",
            "confidence": 0.8,
        }

    return None


def handle_project_context_intent(message: str) -> str | None:
    intent = interpret_project_context_intent(message)

    if not intent:
        return None

    action = intent.get("intent")

    if action == "search_project_text":
        return build_project_text_search_response(message)

    if action == "read_project_file":
        return build_project_file_response(message)

    if action == "analyze_project_file":
        return build_project_file_analysis_response(message)

    if action == "recent_project_files":
        return build_recent_project_files_response(message)

    if action == "project_structure":
        return build_project_structure_response(message)

    return None