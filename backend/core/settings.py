"""Non-secret preferences. Absent a saved choice, preserve existing .env defaults."""
import json
import os
from pathlib import Path
import tempfile
from threading import RLock
from typing import Literal

from pydantic import BaseModel, Field
from backend.core.config import ProviderSettings, PROJECT_ROOT

ROOT = PROJECT_ROOT
SETTINGS_PATH = ROOT / "data" / "settings.json"
_lock = RLock()


class HelixSettings(BaseModel):
    provider: Literal["openai", "ollama"] = "openai"
    openai_model: str = Field(default="gpt-5-mini", min_length=1, max_length=150, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
    ollama_model: str = Field(default="qwen3.5:9b", min_length=1, max_length=200, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")
    muted: bool = False
    access_profile: Literal["private", "public"] = "private"
    voice_muted: bool = False
    voice_volume: float = Field(default=0.95, ge=0, le=1)
    voice: str = Field(default="pt-BR-FranciscaNeural", min_length=1, max_length=100, pattern=r"^[A-Za-z0-9-]+Neural$")
    obsidian_enabled: bool = True

    @property
    def active_model(self):
        return self.openai_model if self.provider == "openai" else self.ollama_model


def defaults():
    settings = ProviderSettings(_env_file=ROOT / ".env")

    gpt = (
        bool(settings.openai_api_key)
        if settings.use_gpt is None
        else settings.use_gpt
    )

    return HelixSettings(
        provider="openai" if gpt else "ollama",
        openai_model=settings.openai_model,
        ollama_model=settings.ollama_model,
    )


def get_settings():
    with _lock:
        if SETTINGS_PATH.exists():
            # Invalid preferences are reported; never silently change providers.
            return HelixSettings.model_validate_json(SETTINGS_PATH.read_text(encoding="utf-8"))
        return defaults()


def save_settings(settings: HelixSettings):
    with _lock:
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=SETTINGS_PATH.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump(settings.model_dump(), file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, SETTINGS_PATH)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
    return settings


def apply_chat_settings(request):
    """Freeze one central choice for the lifetime of this chat request."""
    settings = get_settings()
    request.provider = settings.provider
    request.model = settings.active_model
