import asyncio
from urllib.parse import urlsplit

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from openai import AsyncOpenAI

from backend.core.config import ProviderSettings
from backend.core.runtime_state import get_runtime_state, set_muted, set_access_profile
from backend.core.settings import HelixSettings, get_settings, save_settings, defaults
from scripts.ollama_startup import prepare_local_model


def local_settings_access(request: Request):
    if not request.client or request.client.host not in {"127.0.0.1", "::1"}:
        raise HTTPException(403, "Configurações disponíveis apenas neste computador.")
    origin = request.headers.get("origin")
    if origin:
        parsed = urlsplit(origin)
        if parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.port != request.url.port:
            raise HTTPException(403, "Origem não autorizada para alterar configurações.")


router = APIRouter(prefix="/admin/settings", tags=["Settings"], dependencies=[Depends(local_settings_access)])
_save_lock = asyncio.Lock()


def public_settings(settings):
    return {**settings.model_dump(), "muted": get_runtime_state().muted,
            "access_profile": get_runtime_state().access_profile,
            "active_model": settings.active_model}


@router.get("")
def read_settings():
    return public_settings(get_settings())


def openai_chat_model(name):
    return (name.startswith("gpt-") or name.startswith(("o1", "o3", "o4"))) and not any(
        excluded in name for excluded in ("audio", "realtime", "transcribe", "tts", "image", "search", "codex"))


@router.get("/models")
async def list_models(provider: str):
    if provider == "ollama":
        try:
            async with httpx.AsyncClient(trust_env=False, timeout=5) as client:
                response = await client.get("http://127.0.0.1:11434/api/tags")
                response.raise_for_status()
                names = sorted({model["name"] for model in response.json()["models"]})
            return {"models": names, "available": True, "message": "Modelos instalados neste computador."}
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            return {"models": [], "available": False, "message": "Ollama indisponível. Use Testar conexão para iniciar e preparar o modelo."}
    if provider == "openai":
        try:
            config = ProviderSettings()

            if config.openai_api_key is None:
                return {
                    "models": [],
                    "available": False,
                    "message": "Chave da OpenAI não configurada."
                }

            async with AsyncOpenAI(
                api_key=config.openai_api_key.get_secret_value(),
                timeout=15,
                max_retries=0,
                http_client=httpx.AsyncClient(trust_env=False)
            ) as client:
                models = await client.models.list()
                names = sorted(
                    model.id for model in models.data
                    if openai_chat_model(model.id)
                )

            return {
                "models": names,
                "available": True,
                "message": "Modelos disponíveis na sua conta."
            }

        except Exception:
            return {
                "models": [],
                "available": False,
                "message": "Não foi possível listar os modelos. Confira a conexão e a chave da OpenAI no backend."
            }


async def validate_connection(settings):
    if settings.provider == "ollama":
        try:
            await asyncio.to_thread(
                prepare_local_model,
                settings.ollama_model
            )
            return "Ollama conectado e modelo pronto."

        except RuntimeError as exc:
            raise HTTPException(503, str(exc)) from None

    try:
        config = ProviderSettings()
    except Exception:
        raise HTTPException(
            503,
            "Configuração do provedor OpenAI inválida."
        ) from None

    if config.openai_api_key is None:
        raise HTTPException(
            503,
            "Chave da OpenAI não configurada."
        )

    try:
        async with AsyncOpenAI(
            api_key=config.openai_api_key.get_secret_value(),
            timeout=15,
            max_retries=0,
            http_client=httpx.AsyncClient(trust_env=False)
        ) as client:
            await client.models.retrieve(settings.openai_model)

        return "OpenAI conectada e modelo disponível."

    except Exception:
        raise HTTPException(
            503,
            "Não foi possível acessar esse modelo. Confira o nome, a conexão e a chave da OpenAI no backend."
        ) from None

@router.post("/test")
async def test_connection(settings: HelixSettings):
    async with _save_lock:
        message = await validate_connection(settings)
    return {"ok": True, "message": message}


@router.post("")
async def update_settings(settings: HelixSettings):
    async with _save_lock:
        current = get_settings()
        # Changing only mute or the inactive model doesn't require a network call.
        if (settings.provider, settings.active_model) != (current.provider, current.active_model):
            await validate_connection(settings)
        try:
            save_settings(settings)
        except OSError:
            raise HTTPException(500, "Não foi possível salvar as configurações. A escolha anterior foi mantida.") from None
        set_muted(settings.muted)
        set_access_profile(settings.access_profile)
        if settings.voice_muted:
            from backend.core.voice_control import stop_audio
            stop_audio()
        from backend.core.session_monitor import session
        session.add("INFO", "settings", "Configurações atualizadas pelo painel.")
    return public_settings(settings)


@router.post("/restore-defaults")
async def restore_defaults():
    return await update_settings(defaults())


@router.get("/voice-state")
def audio_state():
    from backend.core.voice_control import voice_state
    return voice_state()


@router.post("/voice/stop")
def stop_voice():
    from backend.core.voice_control import stop_audio
    stop_audio()
    return {"message": "Interrupção solicitada para as falas atuais e pendentes."}


@router.get("/voices")
async def list_voices():
    import edge_tts
    try:
        voices = await asyncio.wait_for(edge_tts.list_voices(), timeout=8)
        return {"models": sorted(v["ShortName"] for v in voices if v["Locale"] in {"pt-BR", "pt-PT"}),
                "available": True, "message": "Vozes em português disponíveis."}
    except Exception:
        return {"models": ["pt-BR-FranciscaNeural", "pt-BR-AntonioNeural"], "available": False,
                "message": "Catálogo indisponível; exibindo vozes padrão."}


@router.post("/voice/test")
def test_voice():
    if get_settings().voice_muted:
        raise HTTPException(409, "Desative o mute e salve antes de testar a voz.")
    from backend.core.voice_handler import speak_text
    speak_text("Olá. Esta é a voz da Helix.")
    return {"message": "Teste da voz salva adicionado à fila de áudio deste computador."}


@router.get("/overview")
async def overview():
    from backend.core.control_overview import get_overview
    return await get_overview()


@router.get("/logs")
def logs(level: str = "", query: str = ""):
    from backend.core.session_monitor import session
    return {"session_id": session.id, "entries": session.logs(level.upper(), query)}


@router.get("/logs/export")
def export_logs(level: str = "", query: str = ""):
    from fastapi.responses import PlainTextResponse
    from backend.core.session_monitor import session, redact
    text = f"Helix — sessão {session.id} — início {session.started_at}\n"
    text += "\n".join(f"{e['time']} | {e['level']} | {e['component']} | {e['message']}"
                      for e in session.logs(level.upper(), query, limit=1500))
    return PlainTextResponse(redact(text), headers={"Content-Disposition": f'attachment; filename="helix-{session.id}.log"'})


@router.post("/integrations/twitch/{action}")
def twitch_action(action: str):
    from backend.core.integrations import connect_twitch, disconnect_twitch
    if action == "connect":
        connect_twitch()
        return {"message": "Conexão solicitada. Acompanhe o estado e os logs da Twitch."}
    if action == "disconnect":
        disconnect_twitch()
        return {"message": "Desconexão solicitada à Twitch."}
    raise HTTPException(404, "Ação desconhecida.")
