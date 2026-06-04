from __future__ import annotations

import re

from backend.modules.web_access.page_fetcher import fetch_page_text
from backend.modules.web_access.response_builder import (
    build_search_and_summary_response,
    build_technical_web_answer,
    build_web_page_response,
    build_web_search_response,
)
from backend.modules.web_access.search_engine import fetch_web_search_results
from backend.modules.web_access.url_safety import extract_url_from_message


def is_web_search_intent(message: str) -> bool:
    text = message.lower().strip()

    search_triggers = [
        "pesquise na internet",
        "pesquisar na internet",
        "pesquisa na internet",
        "procure na internet",
        "procurar na internet",
        "busque na internet",
        "buscar na internet",
        "pesquise na web",
        "pesquisar na web",
        "procure na web",
        "busque na web",
        "pesquise sobre",
        "pesquisar sobre",
        "pesquisa sobre",
        "procure sobre",
        "buscar sobre",
        "busque sobre",
    ]

    return any(trigger in text for trigger in search_triggers)


def clean_search_query(query: str) -> str:
    query = query.strip()

    suffix_patterns = [
        r"\s+e\s+resuma\s*$",
        r"\s+e\s+resume\s*$",
        r"\s+e\s+leia\s*$",
        r"\s+e\s+ler\s*$",
        r"\s+e\s+explique\s*$",
        r"\s+e\s+me\s+explique\s*$",
        r"\s+e\s+resuma\s+a\s+melhor\s+fonte\s*$",
        r"\s+e\s+leia\s+a\s+melhor\s+fonte\s*$",
        r"\s+resuma\s+a\s+melhor\s+fonte\s*$",
        r"\s+leia\s+a\s+melhor\s+fonte\s*$",
        r"\s+resuma\s+o\s+melhor\s+resultado\s*$",
        r"\s+leia\s+o\s+melhor\s+resultado\s*$",
    ]

    for pattern in suffix_patterns:
        query = re.sub(pattern, "", query, flags=re.IGNORECASE).strip()

    query = re.sub(r"[?.!]+$", "", query).strip()

    return query


def extract_search_query(message: str) -> str:
    text = message.strip()

    patterns = [
        r"pesquise na internet sobre\s+(.+)",
        r"pesquisar na internet sobre\s+(.+)",
        r"pesquisa na internet sobre\s+(.+)",
        r"procure na internet sobre\s+(.+)",
        r"procurar na internet sobre\s+(.+)",
        r"busque na internet sobre\s+(.+)",
        r"buscar na internet sobre\s+(.+)",
        r"pesquise na web sobre\s+(.+)",
        r"pesquisar na web sobre\s+(.+)",
        r"procure na web sobre\s+(.+)",
        r"busque na web sobre\s+(.+)",
        r"pesquise sobre\s+(.+)",
        r"pesquisar sobre\s+(.+)",
        r"pesquisa sobre\s+(.+)",
        r"procure sobre\s+(.+)",
        r"buscar sobre\s+(.+)",
        r"busque sobre\s+(.+)",
    ]

    lowered = text.lower()

    for pattern in patterns:
        match = re.search(pattern, lowered, flags=re.IGNORECASE)

        if match:
            query = text[match.start(1):].strip()
            return clean_search_query(query)

    return ""


def wants_search_and_summary(message: str) -> bool:
    text = message.lower().strip()

    summary_triggers = [
        "e resuma",
        "e resume",
        "e leia",
        "e ler",
        "resuma a melhor fonte",
        "resuma o melhor resultado",
        "leia a melhor fonte",
        "leia o melhor resultado",
        "resuma a fonte oficial",
        "resuma automaticamente",
        "me dê um resumo",
        "me de um resumo",
    ]

    return any(trigger in text for trigger in summary_triggers)


def wants_technical_answer(message: str) -> bool:
    text = message.lower().strip()

    technical_triggers = [
        "me explique",
        "explique",
        "explica",
        "me ensine",
        "ensine",
        "como funciona",
        "como usar",
        "para que serve",
        "o que é",
        "o que e",
        "resposta prática",
        "resposta tecnica",
        "resposta técnica",
    ]

    return any(trigger in text for trigger in technical_triggers)


def infer_web_mode_from_message(message: str) -> str | None:
    """
    Infere o modo web a partir da mensagem natural do usuário.

    Retornos:
    - read
    - search
    - summary
    - explain
    - None
    """
    url = extract_url_from_message(message)

    if url:
        return "read"

    if not is_web_search_intent(message):
        return None

    if wants_technical_answer(message):
        return "explain"

    if wants_search_and_summary(message):
        return "summary"

    return "search"


def handle_web_chat_intent(message: str) -> str | None:
    """
    Handler principal para o /chat usar o motor web.

    - detecta modo
    - extrai URL/query
    - executa leitura/busca/resumo/explicação
    """
    mode = infer_web_mode_from_message(message)

    if not mode:
        return None

    if mode == "read":
        lowered = message.lower()
        url = extract_url_from_message(message)

        if not url:
            return None

        trigger_words = [
            "leia",
            "ler",
            "consulta",
            "consulte",
            "acessa",
            "acesse",
            "abre",
            "abra",
            "olha",
            "veja",
            "resume",
            "resuma",
            "o que tem",
            "o que diz",
        ]

        if not any(word in lowered for word in trigger_words):
            return None

        result = fetch_page_text(url)
        return build_web_page_response(result)

    query = extract_search_query(message)

    if not query:
        return "Entendi que você quer usar a web, mas não achei o termo da busca."

    results = fetch_web_search_results(query)

    if mode == "explain":
        return build_technical_web_answer(query, results)

    if mode == "summary":
        return build_search_and_summary_response(query, results)

    if mode == "search":
        return build_web_search_response(query, results)

    return None


def handle_web_access_intent(message: str) -> str | None:
    """
    Compatibilidade com o chat_service atual.

    Internamente delega para handle_web_chat_intent.
    """
    return handle_web_chat_intent(message)