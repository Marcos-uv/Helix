from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

from backend.modules.web_access.text_cleaner import clean_block
from backend.modules.web_access.url_safety import get_domain
from backend.modules.web_access.web_config import SEARCH_RESULT_BLOCKED_DOMAINS
from backend.modules.web_access.web_models import WebSearchResult


class DuckDuckGoHTMLSearchParser(HTMLParser):
    def __init__(self):
        super().__init__()

        self.results: list[WebSearchResult] = []

        self._inside_result_link = False
        self._inside_snippet = False

        self._current_url = ""
        self._current_title_parts: list[str] = []
        self._current_snippet_parts: list[str] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        attrs_dict = dict(attrs)
        class_name = attrs_dict.get("class", "") or ""

        if tag == "a" and "result__a" in class_name:
            self._inside_result_link = True
            self._current_url = attrs_dict.get("href", "") or ""
            self._current_title_parts = []
            self._current_snippet_parts = []

        if tag in {"a", "div"} and "result__snippet" in class_name:
            self._inside_snippet = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._inside_result_link:
            self._inside_result_link = False

            title = clean_block(" ".join(self._current_title_parts))
            url = self._clean_duckduckgo_url(self._current_url)

            if title and url:
                domain = get_domain(url)

                if domain not in SEARCH_RESULT_BLOCKED_DOMAINS:
                    self.results.append(
                        WebSearchResult(
                            title=title,
                            url=url,
                            snippet="",
                            domain=domain,
                        )
                    )

        if tag in {"a", "div"} and self._inside_snippet:
            self._inside_snippet = False

            snippet = clean_block(" ".join(self._current_snippet_parts))

            if snippet and self.results:
                last = self.results[-1]

                if not last.snippet:
                    last.snippet = snippet

    def handle_data(self, data: str) -> None:
        if self._inside_result_link:
            self._current_title_parts.append(data)

        if self._inside_snippet:
            self._current_snippet_parts.append(data)

    def _clean_duckduckgo_url(self, url: str) -> str:
        if not url:
            return ""

        url = url.strip()

        if url.startswith("//"):
            url = "https:" + url

        if url.startswith("/l/?"):
            url = "https://duckduckgo.com" + url

        if "duckduckgo.com/l/?" in url and "uddg=" in url:
            parsed = urlparse(url)
            query_parts = parsed.query.split("&")

            for part in query_parts:
                if part.startswith("uddg="):
                    return unquote(part.replace("uddg=", "", 1))

        return url