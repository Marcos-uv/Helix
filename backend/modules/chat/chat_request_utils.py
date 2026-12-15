from __future__ import annotations
from backend.core.config import get_identity_settings

from backend.ai.factory import get_provider


def get_request_user_name(request) -> str:
    user_name = getattr(request, "user_name", None)

    if not user_name:
        return get_identity_settings().helix_user_name

    clean_name = str(user_name).strip()

    if not clean_name:
        return get_identity_settings().helix_user_name

    return clean_name


def get_voice_mode(request) -> bool:
    return bool(getattr(request, "voice_mode", False))


def get_selected_provider(request):
    provider_name = getattr(request, "provider", "auto")
    return get_provider(provider_name)