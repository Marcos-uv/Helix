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
    user_name: str = "usuario"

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
