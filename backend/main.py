import asyncio
import json
import logging
from contextlib import suppress, asynccontextmanager
from pathlib import Path

from backend.core.logging_config import configure_logging


configure_logging()
logger = logging.getLogger(__name__)

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.api.system_routes import router as system_router
from backend.api.obsidian_routes import router as obsidian_router
from backend.api.memory_routes import router as memory_router
from backend.api.voice_routes import router as voice_router
from backend.api.dev_environment_routes import router as dev_environment_router

from backend.core.database import get_db, init_db, dispose_engine
from backend.modules.obsidian.obsidian_config import ensure_obsidian_structure

from backend.modules.obsidian.log_writer import (
    log_error_to_obsidian,
    log_event_to_obsidian,
)

from fastapi.responses import FileResponse

from backend.schemas.chat_schema import ChatRequest
from backend.modules.chat.chat_orchestrator import process_chat_logic
from backend.api import app_registry_routes
from backend.api.routes.web_routes import router as web_router
from backend.api.routes import conversation_routes
from backend.api.routes.system_detail_routes import router as system_detail_router
from backend.api.routes.system_diagnostic_routes import router as system_diagnostic_router
from backend.api.admin_routes import router as admin_router
from backend.api.library_routes import router as library_router
from backend.api.settings_routes import router as settings_router

PROJECT_VERSION = (Path(__file__).resolve().parent.parent / "VERSION").read_text(encoding="utf-8").strip()

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        if not init_db():
            raise RuntimeError(
                "Não foi possível inicializar o banco de dados da Helix."
            )

        logger.info("Banco de dados inicializado.")

        try:
            ensure_obsidian_structure()

            log_event_to_obsidian(
                event="Backend iniciado.",
                context="startup",
                details="FastAPI iniciou e verificou a estrutura do Obsidian.",
            )

        except Exception as exc:
            logger.warning(
                "Erro ao registrar evento de startup no Obsidian: %s",
                exc,
            )

        yield

    finally:
        try:
            from backend.core.integrations import shutdown_managed_twitch

            shutdown_managed_twitch()

        finally:
            dispose_engine()
            logger.info("Conexões do banco liberadas.")


app = FastAPI(
    title="Helix",
    version=PROJECT_VERSION,
    lifespan=lifespan,
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Erro global em %s %s", request.method, request.url.path)

    try:
        log_error_to_obsidian(
            error=str(exc),
            context=f"{request.method} {request.url.path}",
        )
    except Exception as log_exc:
        logger.warning("Erro ao registrar erro global no Obsidian: %s", log_exc)

    return JSONResponse(
        status_code=500,
        content={
            "error": str(exc),
            "response": "Erro interno no Helix.",
        },
    )


app.add_middleware(GZipMiddleware, minimum_size=1000)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
FAVICON_PATH = FRONTEND_DIR / "assets" / "logo-helix.png"


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(FAVICON_PATH, media_type="image/png")

if FRONTEND_DIR.exists():
    app.mount(
        "/app",
        StaticFiles(directory=FRONTEND_DIR, html=True),
        name="frontend",
    )

@app.get("/")
def home():
    return {
        "message": "Helix backend rodando!",
        "app": "/app",
        "status": "/status",
    }


@app.get("/status")
def status():
    return {
        "status": "ok",
    }


app.include_router(system_router)
app.include_router(obsidian_router)
app.include_router(memory_router)
app.include_router(voice_router)
app.include_router(dev_environment_router)

app.include_router(app_registry_routes.router)
app.include_router(web_router)
app.include_router(conversation_routes.router)
app.include_router(system_detail_router)
app.include_router(system_diagnostic_router)
app.include_router(admin_router)
app.include_router(library_router)
app.include_router(settings_router)

@app.post("/chat")
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    return await process_chat_logic(request, db)


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest, db: Session = Depends(get_db)):
    async def event_stream():
        from backend.core.voice_control import voice_state
        yield json.dumps({"type": "settings", "data": voice_state()}) + "\n"
        queue = asyncio.Queue()
        streamed_any_token = False

        async def on_token(token: str):
            await queue.put(("token", token))

        async def run_chat():
            try:
                result = await process_chat_logic(request, db, on_token=on_token)
                await queue.put(("result", result))
            except Exception as exc:
                error_message = str(exc).strip() or type(exc).__name__
                logger.exception("Erro no streaming do chat: %s", error_message)
                await queue.put(("error", error_message))
            finally:
                await queue.put(("done", None))

        task = asyncio.create_task(run_chat())

        try:
            while True:
                event, data = await queue.get()

                if event == "done":
                    break

                if event == "token":
                    streamed_any_token = True

                payload = {"type": event, "data": data}

                if event == "result":
                    payload["streamed"] = streamed_any_token

                yield json.dumps(payload, ensure_ascii=False) + "\n"
        finally:
            if not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
