from backend.core.config import get_identity_settings
from typing import Literal

from pydantic import BaseModel, Field


ContextMode = Literal["private_chat", "public_chat", "helix_console"]
ChatSource = Literal[
    "chat",
    "command_center",
    "twitch",
    "public_simulator",
    "private_live_test",
]


class ChatRequest(BaseModel):
    message: str
    request_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{16,64}$")
    user_name: str = Field(
        default_factory=lambda: get_identity_settings().helix_user_name
    )

    conversation_id: int | None = None

    provider: str = "auto"
    model: str = "gpt-5-mini"

    temperature: float = Field(default=0.8, ge=0, le=2)
    top_p: float = Field(default=0.9, ge=0, le=1)
    num_predict: int = Field(default=512, ge=32, le=4096)

    voice_mode: bool = False

    context_mode: ContextMode = "private_chat"
    source: ChatSource = "chat"


class TTSRequest(BaseModel):
    text: str
    request_id: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{16,64}$")
    chunk_index: int | None = Field(default=None, ge=0)


class VoicePlaybackMetric(BaseModel):
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{16,64}$")
    event: Literal["audio_prepared", "first_audio", "chunk_started", "completed", "cancelled"]
    elapsed_ms: float = Field(ge=0, le=3_600_000)
    chunk_index: int | None = Field(default=None, ge=0)
    gap_ms: float | None = Field(default=None, ge=0, le=3_600_000)
    audio_duration_ms: float | None = Field(default=None, ge=0, le=3_600_000)
    audio_peak: float | None = Field(default=None, ge=0, le=1)
