from __future__ import annotations

from backend.core.tts_cleaner import clean_text_for_tts


def build_chat_response(text: str, request=None, conversation_id=None) -> dict:
    provider = getattr(request, "provider", "auto") if request else "auto"
    model = getattr(request, "model", None) if request else None

    if conversation_id is None and request is not None:
        conversation_id = getattr(request, "conversation_id", None)

    return {
        "response": text,
        "speech_response": clean_text_for_tts(text),
        "provider": provider,
        "model": model,
        "conversation_id": conversation_id,
    }