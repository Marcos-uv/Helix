from __future__ import annotations

from urllib.parse import quote_plus
from urllib.request import Request, urlopen

from backend.modules.web_access.search_parser import DuckDuckGoHTMLSearchParser
from backend.modules.web_access.web_config import (
    MAX_SEARCH_RESULTS,
    SEARCH_TIMEOUT_SECONDS,
)
from backend.modules.web_access.web_models import WebSearchResult


def fetch_web_search_results(query: str) -> list[WebSearchResult]:
    query = query.strip()

    if not query:
        return []

    search_url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"

    request = Request(
        search_url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )

    try:
        with urlopen(request, timeout=SEARCH_TIMEOUT_SECONDS) as response:
            raw = response.read(400_000)

    except Exception as exc:
        print(f"Erro ao pesquisar na web: {exc}")
        return []

    html = raw.decode("utf-8", errors="ignore")

    parser = DuckDuckGoHTMLSearchParser()
    parser.feed(html)

    unique_results: list[WebSearchResult] = []
    seen_urls: set[str] = set()

    for result in parser.results:
        if not result.url or result.url in seen_urls:
            continue

        seen_urls.add(result.url)
        unique_results.append(result)

        if len(unique_results) >= MAX_SEARCH_RESULTS:
            break

    return unique_results