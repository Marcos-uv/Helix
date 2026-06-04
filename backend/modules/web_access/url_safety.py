from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from backend.modules.web_access.web_config import (
    ALLOWED_DOMAINS,
    BLOCKED_EXTENSIONS,
    SENSITIVE_KEYWORDS,
)


def normalize_domain(domain: str) -> str:
    domain = domain.lower().strip()

    if domain.startswith("www."):
        return domain[4:]

    return domain


def get_domain(url: str) -> str | None:
    try:
        parsed = urlparse(url)

        if parsed.scheme not in {"http", "https"}:
            return None

        if not parsed.netloc:
            return None

        return normalize_domain(parsed.netloc)

    except Exception:
        return None


def is_domain_allowed(url: str) -> bool:
    domain = get_domain(url)

    if not domain:
        return False

    allowed_normalized = {normalize_domain(item) for item in ALLOWED_DOMAINS}

    if domain in allowed_normalized:
        return True

    for allowed in allowed_normalized:
        if domain.endswith("." + allowed):
            return True

    return False


def classify_url_risk(url: str) -> dict[str, Any]:
    parsed = urlparse(url)
    path = parsed.path.lower()
    lowered_url = url.lower()

    extension_risk = any(path.endswith(ext) for ext in BLOCKED_EXTENSIONS)
    sensitive_risk = any(keyword in lowered_url for keyword in SENSITIVE_KEYWORDS)

    if extension_risk:
        return {
            "risk": "blocked",
            "reason": "A URL parece apontar para download/arquivo executável ou compactado.",
        }

    if sensitive_risk:
        return {
            "risk": "medium",
            "reason": "A URL parece envolver login, senha, token, pagamento ou área sensível.",
        }

    if not is_domain_allowed(url):
        return {
            "risk": "blocked",
            "reason": "Domínio não está na lista de leitura permitida do Helix.",
        }

    return {
        "risk": "low",
        "reason": "URL permitida para leitura básica.",
    }


def extract_url_from_message(message: str) -> str | None:
    match = re.search(r"https?://[^\s)>\]]+", message)

    if match:
        return match.group(0).strip().rstrip(".,;")

    return None