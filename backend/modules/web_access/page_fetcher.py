from __future__ import annotations

import socket
from urllib.request import Request, urlopen

from backend.modules.web_access.html_extractors import TextExtractor
from backend.modules.web_access.text_cleaner import is_noise_line
from backend.modules.web_access.url_safety import classify_url_risk, get_domain
from backend.modules.web_access.web_config import (
    MAX_PAGE_BYTES,
    REQUEST_TIMEOUT_SECONDS,
)
from backend.modules.web_access.web_models import WebFetchResult


def fetch_page_text(url: str) -> WebFetchResult:
    risk_info = classify_url_risk(url)
    domain = get_domain(url)

    if risk_info["risk"] == "blocked":
        return WebFetchResult(
            ok=False,
            url=url,
            domain=domain,
            risk="blocked",
            reason=risk_info["reason"],
        )

    try:
        socket.setdefaulttimeout(REQUEST_TIMEOUT_SECONDS)

        request = Request(
            url,
            headers={
                "User-Agent": (
                    "HelixLocalAssistant/0.1 "
                    "(read-only research; local personal assistant)"
                ),
                "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.1",
            },
            method="GET",
        )

        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            content_type = response.headers.get("Content-Type", "")

            if "text/html" not in content_type and "text/plain" not in content_type:
                return WebFetchResult(
                    ok=False,
                    url=url,
                    domain=domain,
                    risk=risk_info["risk"],
                    reason=f"Tipo de conteúdo não permitido para leitura básica: {content_type}",
                )

            raw = response.read(MAX_PAGE_BYTES + 1)

        if len(raw) > MAX_PAGE_BYTES:
            raw = raw[:MAX_PAGE_BYTES]

        html = raw.decode("utf-8", errors="replace")

        parser = TextExtractor()
        parser.feed(html)

        text = parser.get_text()
        headings = [
            heading
            for heading in parser.headings
            if 3 <= len(heading) <= 100 and not is_noise_line(heading)
        ][:10]
        links = list(dict.fromkeys(parser.links))[:8]

        if not text:
            return WebFetchResult(
                ok=False,
                url=url,
                domain=domain,
                risk=risk_info["risk"],
                bytes_read=len(raw),
                reason="A página foi acessada, mas não consegui extrair texto útil depois dos filtros.",
            )

        return WebFetchResult(
            ok=True,
            url=url,
            domain=domain,
            title=parser.title,
            text=text,
            headings=headings,
            links=links,
            risk=risk_info["risk"],
            bytes_read=len(raw),
            reason=risk_info["reason"],
        )

    except Exception as exc:
        return WebFetchResult(
            ok=False,
            url=url,
            domain=domain,
            risk=risk_info["risk"],
            reason=f"Erro ao acessar página: {type(exc).__name__}: {exc}",
        )