from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WebFetchResult:
    ok: bool
    url: str
    title: str | None = None
    text: str | None = None
    headings: list[str] | None = None
    links: list[str] | None = None
    reason: str | None = None
    domain: str | None = None
    risk: str = "low"
    bytes_read: int = 0


@dataclass
class WebSearchResult:
    title: str
    url: str
    snippet: str
    domain: str | None = None