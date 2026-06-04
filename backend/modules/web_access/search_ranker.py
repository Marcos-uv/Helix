from __future__ import annotations

import re
from typing import Any

from backend.modules.web_access.url_safety import normalize_domain
from backend.modules.web_access.web_config import OFFICIAL_SOURCE_MAP
from backend.modules.web_access.web_models import WebSearchResult


def get_expected_official_domains(query: str) -> list[str]:
    query_lower = query.lower()
    expected_domains: list[str] = []

    for keyword, domains in OFFICIAL_SOURCE_MAP.items():
        if keyword in query_lower:
            expected_domains.extend(domains)

    unique_domains: list[str] = []
    seen: set[str] = set()

    for domain in expected_domains:
        normalized = normalize_domain(domain)

        if normalized in seen:
            continue

        seen.add(normalized)
        unique_domains.append(normalized)

    return unique_domains


def score_search_result_for_summary(result: WebSearchResult, query: str) -> int:
    score = 0

    domain = (result.domain or "").lower()
    title = (result.title or "").lower()
    url = (result.url or "").lower()
    snippet = (result.snippet or "").lower()
    query_lower = query.lower()

    expected_official_domains = get_expected_official_domains(query)

    general_official_domains = [
        "fastapi.tiangolo.com",
        "pydantic.dev",
        "docs.python.org",
        "docs.sqlalchemy.org",
        "postgresql.org",
        "developer.mozilla.org",
        "react.dev",
        "vite.dev",
        "tailwindcss.com",
        "docs.github.com",
        "learn.microsoft.com",
        "platform.openai.com",
        "openai.com",
        "ollama.com",
        "help.obsidian.md",
        "code.visualstudio.com",
    ]

    lower_quality_domains = [
        "medium.com",
        "geeksforgeeks.org",
        "datacamp.com",
    ]

    if domain in expected_official_domains:
        score += 90

    elif domain in general_official_domains:
        score += 45

    if any(
        part in url
        for part in ["/docs", "/documentation", "/tutorial", "/reference", "/learn", "/guide"]
    ):
        score += 18

    if "docs" in title or "documentation" in title:
        score += 14

    if "reference" in title or "api" in title:
        score += 10

    if "tutorial" in title or "guide" in title:
        score += 8

    query_words = [
        word
        for word in re.split(r"\W+", query_lower)
        if len(word) >= 4
    ]

    for word in query_words:
        if word in title:
            score += 8

        if word in url:
            score += 5

        if word in snippet:
            score += 3

    if domain in lower_quality_domains:
        score -= 25

    if "medium.com" in url:
        score -= 20

    if "login" in url or "signin" in url or "signup" in url:
        score -= 30

    return score


def web_search_result_to_dict(result: WebSearchResult) -> dict[str, Any]:
    return {
        "title": result.title,
        "url": result.url,
        "domain": result.domain,
        "snippet": result.snippet,
    }


def rank_web_search_results(
    query: str,
    results: list[WebSearchResult],
) -> list[WebSearchResult]:
    return sorted(
        results,
        key=lambda item: score_search_result_for_summary(item, query),
        reverse=True,
    )


def get_source_type(query: str, domain: str | None) -> str:
    expected_domains = get_expected_official_domains(query)

    if (domain or "").lower() in expected_domains:
        return "fonte oficial esperada"

    return "melhor fonte encontrada"