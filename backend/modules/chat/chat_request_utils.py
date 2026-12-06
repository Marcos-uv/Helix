from __future__ import annotations
from backend.core.local_config import DEFAULT_USER_NAME

from backend.ai.factory import get_provider


def get_request_user_name(request) -> str:
    user_name = getattr(request, "user_name", None)

    if not user_name:
        return DEFAULT_USER_NAME

    clean_name = str(user_name).strip()

    if not clean_name:
        return DEFAULT_USER_NAME

    return clean_name


def get_voice_mode(request) -> bool:
    return bool(getattr(request, "voice_mode", False))


def get_selected_provider(request):
    provider_name = getattr(request, "provider", "auto")
    return get_provider(provider_name)