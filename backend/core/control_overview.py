"""Read-only component status for the settings panel."""
import asyncio
import os
from contextlib import closing

import httpx
import psutil

from backend.core.integrations import twitch_status
from backend.core.session_monitor import session
from backend.core.settings import get_settings
from backend.core.voice_control import local_queue
from backend.core.config import InfrastructureSettings


def database_status():
    import psycopg2

    try:
        config = InfrastructureSettings()

        if config.database_url is None:
            return {
                "state": "indisponível",
                "detail": "Banco de dados não configurado.",
            }

        url = config.database_url.get_secret_value().replace(
            "postgresql+psycopg2://",
            "postgresql://",
            1,
        )

        with closing(
            psycopg2.connect(url, connect_timeout=2)
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")

        return {
            "state": "disponível",
            "detail": "Banco respondendo.",
        }

    except Exception:
        return {
            "state": "indisponível",
            "detail": "Não foi possível consultar o banco configurado.",
        }

async def loaded_models():
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=2) as client:
            response = await client.get("http://127.0.0.1:11434/api/ps")
            response.raise_for_status()
            return [{"name": item["name"], "memory_mb": round(item.get("size", 0) / 1048576),
                     "vram_mb": round(item.get("size_vram", 0) / 1048576)} for item in response.json()["models"]], "disponível"
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return [], "indisponível"


async def get_overview():
    from backend.modules.obsidian.obsidian_config import OBSIDIAN_VAULT_PATH
    database, (models, ollama) = await asyncio.gather(asyncio.to_thread(database_status), loaded_models())
    settings = get_settings()
    vault_exists = OBSIDIAN_VAULT_PATH.exists()
    twitch = await asyncio.to_thread(twitch_status)
    from backend.core.runtime_state import get_runtime_state
    return {**session.summary(), "access_profile": get_runtime_state().access_profile,
            "backend_memory_mb": round(psutil.Process(os.getpid()).memory_info().rss / 1048576),
            "system_memory_percent": psutil.virtual_memory().percent,
            "loaded_models": models, "ollama_state": ollama, "local_audio": local_queue(),
            "integrations": {"database": database, "twitch": {"state": twitch["state"], "detail": twitch.get("channel", "")},
                "obsidian": {"state": "pausado" if not settings.obsidian_enabled else "disponível" if vault_exists else "pasta não encontrada",
                             "detail": str(OBSIDIAN_VAULT_PATH)}}}
