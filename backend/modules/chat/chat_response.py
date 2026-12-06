from __future__ import annotations

import re

from backend.core.tts_cleaner import clean_text_for_tts
from backend.core.settings import get_settings


def sanitize_public_text(text: str) -> str:
    if not text:
        return text

    clean_text = text

    replacements = [
        (r"\bpro\s+host\b", "pro lado de cá"),
        (r"\bpara\s+o\s+host\b", "para o lado de cá"),
        (r"\bdo\s+host\b", "do lado de cá"),
        (r"\bo\s+host\b", "o lado de cá"),
        (r"\bhost\b", "lado de cá"),
    ]

    for pattern, replacement in replacements:
        clean_text = re.sub(
            pattern,
            replacement,
            clean_text,
            flags=re.IGNORECASE,
        )

    return clean_text


def build_chat_response(text: str, request=None, conversation_id=None) -> dict:
    provider = getattr(request, "provider", "auto") if request else "auto"
    model = getattr(request, "model", None) if request else None
    context_mode = (
        getattr(request, "context_mode", "private_chat")
        if request
        else "private_chat"
    )

    if context_mode == "public_chat":
        text = sanitize_public_text(text)

    if conversation_id is None and request is not None:
        conversation_id = getattr(request, "conversation_id", None)

    return {
        "response": text,
        "speech_response": clean_text_for_tts(text),
        "provider": provider,
        "model": model,
        "conversation_id": conversation_id,
        "voice_muted": get_settings().voice_muted,
    }
