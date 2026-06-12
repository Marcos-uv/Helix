from __future__ import annotations

import re

from backend.modules.web_access.web_config import (
    MENU_KEYWORDS,
    NOISY_PHRASES,
)


def clean_heading(text: str) -> str:
    text = text.replace("¶", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def clean_block(text: str) -> str:
    text = text.replace("¶", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def is_noise_line(line: str) -> bool:
    lowered = line.lower().strip()

    if not lowered:
        return True

    if any(phrase in lowered for phrase in NOISY_PHRASES):
        return True

    language_hits = sum(
        token in lowered
        for token in [
            "english",
            "deutsch",
            "español",
            "français",
            "日本語",
            "한국어",
            "português",
            "русский",
            "中文",
        ]
    )

    if language_hits >= 2:
        return True

    return False


def looks_like_menu_dump(line: str) -> bool:
    lowered = line.lower()
    menu_hits = sum(1 for keyword in MENU_KEYWORDS if keyword in lowered)

    if menu_hits >= 6 and len(line) > 350:
        return True

    if len(line) > 900:
        return True

    words = line.split()

    if len(words) > 90 and line.count(".") <= 2:
        return True

    return False


def is_useful_block(block: str) -> bool:
    if not block:
        return False

    if is_noise_line(block):
        return False

    if looks_like_menu_dump(block):
        return False

    if len(block) < 35:
        return False

    has_sentence_signal = any(mark in block for mark in [".", ":", ";", "—", "-"])
    has_technical_signal = any(
        word in block.lower()
        for word in [
            "fastapi",
            "python",
            "framework",
            "api",
            "documentation",
            "install",
            "example",
            "openapi",
            "pydantic",
            "database",
            "async",
            "security",
            "deployment",
            "model",
            "dataset",
            "postgresql",
            "sqlalchemy",
            "obsidian",
            "github",
            "react",
            "hook",
            "router",
            "validation",
            "request",
            "response",
        ]
    )

    if not has_sentence_signal and not has_technical_signal:
        return False

    return True


def dedupe_blocks(blocks: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()

    for block in blocks:
        normalized = re.sub(r"\W+", " ", block.lower()).strip()

        if normalized in seen:
            continue

        if any(normalized and normalized in old for old in seen):
            continue

        seen.add(normalized)
        result.append(block)

    return result