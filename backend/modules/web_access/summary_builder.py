from __future__ import annotations

import re

from backend.modules.web_access.text_cleaner import (
    clean_block,
    dedupe_blocks,
    is_useful_block,
    looks_like_menu_dump,
)
from backend.modules.web_access.web_config import (
    NOISY_PHRASES,
    PRACTICAL_SUMMARY_KEYWORDS,
    TECHNICAL_NOISE_KEYWORDS,
)
from backend.modules.web_access.web_models import WebFetchResult


def score_block(block: str, domain: str | None) -> int:
    lowered = block.lower()
    score = 0

    strong_keywords = [
        "fastapi",
        "python",
        "framework",
        "api",
        "openapi",
        "type hints",
        "pydantic",
        "async",
        "database",
        "sqlalchemy",
        "postgresql",
        "security",
        "deployment",
        "testing",
        "model",
        "dataset",
        "agent",
        "memory",
        "rag",
        "obsidian",
        "github",
        "react",
        "hook",
        "router",
        "validation",
        "request",
        "response",
    ]

    for keyword in strong_keywords:
        if keyword in lowered:
            score += 3

    if 80 <= len(block) <= 420:
        score += 3
    elif len(block) > 700:
        score -= 4

    if "." in block:
        score += 1

    if ":" in block:
        score += 1

    if looks_like_menu_dump(block):
        score -= 10

    if any(phrase in lowered for phrase in NOISY_PHRASES):
        score -= 8

    return score


def score_practical_summary_block(block: str, domain: str | None = None) -> int:
    text = block.lower().strip()
    score = 0

    if not text:
        return -999

    length = len(text)

    if 80 <= length <= 420:
        score += 20
    elif 40 <= length < 80:
        score += 8
    elif length > 650:
        score -= 20

    for keyword in PRACTICAL_SUMMARY_KEYWORDS:
        if keyword in text:
            score += 8

    for keyword in TECHNICAL_NOISE_KEYWORDS:
        if keyword in text:
            score -= 18

    if text.count("__") >= 1:
        score -= 35

    if text.count("(") >= 4 or text.count(")") >= 4:
        score -= 10

    if text.count("{") >= 1 or text.count("}") >= 1:
        score -= 10

    if looks_like_menu_dump(text):
        score -= 30

    word_count = len(text.split())

    if word_count < 8:
        score -= 15

    if domain in {
        "fastapi.tiangolo.com",
        "pydantic.dev",
        "docs.python.org",
        "docs.sqlalchemy.org",
        "react.dev",
        "developer.mozilla.org",
    }:
        score += 5

    return score


def build_simple_summary(
    text: str,
    domain: str | None = None,
    max_items: int = 5,
) -> list[str]:
    blocks = [line.strip() for line in text.splitlines() if line.strip()]
    blocks = [block for block in blocks if is_useful_block(block)]

    if not blocks:
        return [
            "Consegui acessar a página, mas os filtros não encontraram parágrafos claros para resumir."
        ]

    ranked = sorted(
        blocks,
        key=lambda item: score_block(item, domain),
        reverse=True,
    )

    selected: list[str] = []

    for block in ranked:
        if len(block) > 420:
            block = block[:420].rsplit(" ", 1)[0].strip() + "..."

        if block not in selected:
            selected.append(block)

        if len(selected) >= max_items:
            break

    return selected


def build_practical_summary(
    text: str,
    domain: str | None = None,
    max_items: int = 6,
) -> list[str]:
    blocks = dedupe_blocks(
        [
            clean_block(block)
            for block in re.split(r"\n+|(?<=[.!?])\s+", text)
            if clean_block(block)
        ]
    )

    scored_blocks: list[tuple[int, str]] = []

    for block in blocks:
        if not is_useful_block(block):
            continue

        score = score_practical_summary_block(block, domain)

        if score <= 0:
            continue

        scored_blocks.append((score, block))

    scored_blocks.sort(key=lambda item: item[0], reverse=True)

    selected: list[str] = []

    for _, block in scored_blocks:
        if block in selected:
            continue

        selected.append(block)

        if len(selected) >= max_items:
            break

    if selected:
        return selected

    return build_simple_summary(text, domain, max_items=max_items)


def build_usefulness_notes(result: WebFetchResult) -> list[str]:
    domain = result.domain or ""
    text = (result.text or "").lower()
    notes: list[str] = []

    if "fastapi" in domain or "fastapi" in text:
        notes.extend(
            [
                "Revisar a organização de rotas e separar melhor endpoints em routers.",
                "Verificar uso correto de Pydantic, CORS, lifespan, testes e deploy.",
                "Usar a documentação como referência para melhorar `/chat`, `/tts`, `/system` e futuros endpoints.",
            ]
        )

    if "sqlalchemy" in domain or "sqlalchemy" in text:
        notes.extend(
            [
                "Melhorar a camada de banco, sessões, queries e models do PostgreSQL.",
            ]
        )

    if "postgresql" in domain or "postgresql" in text:
        notes.extend(
            [
                "Pesquisar otimização, backup, índices e estrutura da memória do Helix.",
            ]
        )

    if "huggingface" in domain or "model" in text or "dataset" in text:
        notes.extend(
            [
                "Catalogar modelos, datasets e ideias de IA sem baixar nada automaticamente.",
            ]
        )

    if "obsidian" in domain or "obsidian" in text:
        notes.extend(
            [
                "Melhorar a integração com o Helix Brain e organização das notas.",
            ]
        )

    if "github.com" in domain:
        notes.extend(
            [
                "Ler README, issues e exemplos de implementação sem clonar ou executar código.",
            ]
        )

    if not notes:
        notes.append(
            "Usar como fonte de consulta, mas validar antes de transformar em decisão no projeto."
        )

    return list(dict.fromkeys(notes))[:4]