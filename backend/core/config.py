from pathlib import Path
from typing import Literal
from pydantic import SecretStr, field_validator, Field, AliasChoices
from pydantic_settings import BaseSettings, SettingsConfigDict

from functools import lru_cache

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"

class HelixBaseSettings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=ENV_PATH,
        env_file_encoding="utf-8-sig",
        extra="ignore",
        case_sensitive=False,
        hide_input_in_errors=True,
    )

    @staticmethod
    def normalize_boolean(value):
        if isinstance(value, str):
            value = value.strip().lower()

            if value == "sim":
                return True

            if value in ("não", "nao"):
                return False

        return value

    @staticmethod
    def normalize_secret(
        value: SecretStr | None
    ) -> SecretStr | None:

        if value is None:
            return None

        secret = value.get_secret_value().strip()

        return SecretStr(secret) if secret else None

class InfrastructureSettings(HelixBaseSettings):

    database_url: SecretStr | None = None

    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8001, ge=1, le=65535)
    helix_api_url: str = "http://127.0.0.1:8001/chat"

    helix_log_level: Literal[
        "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
    ] = "INFO"

    helix_project_root: Path = PROJECT_ROOT

    obsidian_root_path: Path | None = None
    obsidian_brain_path: Path | None = None
    obsidian_logs_path: Path | None = None
    obsidian_vault_name: str | None = Field(
    default=None,
    validation_alias="HELIX_OBSIDIAN_VAULT_NAME"
    )

    #Validadedor do Banco de Dados
    @field_validator("database_url")
    @classmethod
    def validate_database_url(
        cls, value: SecretStr  | None
    ) -> SecretStr | None:

        if value is None:
            return None

        url = value.get_secret_value().strip()

        if not url:
            raise ValueError("DATABASE_URL está vazia.")

        if not url.startswith(
            ("postgresql://", "postgresql+psycopg2://")
        ):
            raise ValueError("DATABASE_URL deve utilizar o PostgreSQL.")

        return SecretStr(url)

    #Normaliza os caminhos para serem absolutos e expandidos
    @field_validator(
        "helix_project_root",
        "obsidian_root_path",
        "obsidian_brain_path",
        "obsidian_logs_path",
    )
    @classmethod
    def normalize_path(cls, value: Path | None) -> Path | None:

        if value is None:
            return None

        value = value.expanduser()

        if not value.is_absolute():
            value = PROJECT_ROOT / value

        return value.resolve()

    @field_validator("helix_log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value):
        if isinstance(value, str):
            return value.strip().upper()

        return value


class ProviderSettings(HelixBaseSettings):

    openai_api_key: SecretStr | None = None

    openai_model: str = "gpt-5-mini"
    helix_gpt5_mini_reasoning_effort: str = "low"

    ollama_model: str = "qwen3.5:9b"
    ollama_keep_alive: str = "1h"

    use_gpt: bool  | None = Field(
        default=None,
        validation_alias=AliasChoices("USE_GPT", "USER_GPT"),
    )

    @field_validator("openai_api_key")
    @classmethod
    def normalize_api_key(
        cls, value: SecretStr | None
    ) -> SecretStr | None:

        return cls.normalize_secret(value)

    @field_validator("use_gpt", mode="before")
    @classmethod
    def validate_use_gpt(cls, value):
        return cls.normalize_boolean(value)

class VoiceSettings(HelixBaseSettings):

    edge_tts_enabled: bool = True
    helix_tts_debug_audio: bool = True
    openai_transcribe_model: str = "gpt-4o-mini-transcribe"

    @field_validator(
        "edge_tts_enabled",
        "helix_tts_debug_audio",
        mode="before",
    )
    @classmethod
    def validate_boolean(cls, value):
        return cls.normalize_boolean(value)


class TwitchSettings(HelixBaseSettings):

    twitch_bot_token: SecretStr | None = None
    twitch_bot_nick: str = ""
    twitch_channel: str = ""

    helix_twitch_observe_url: str = ("http://127.0.0.1:8001/library/twitch/observe")

    @field_validator("twitch_bot_token")
    @classmethod
    def normalize_token(
        cls, value: SecretStr | None
    ) -> SecretStr | None:

        return cls.normalize_secret(value)

class IdentitySettings(HelixBaseSettings):

    helix_user_name: str = "usuario"

    @field_validator("helix_user_name")
    @classmethod
    def normalize_user_name(cls,value: str) -> str:
        return  value.strip() or "usuario"


@lru_cache(maxsize=1)
def get_identity_settings() -> IdentitySettings:
    return IdentitySettings()