import logging
import json
import tempfile
from time import perf_counter
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, Response, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from backend.core.config import ProviderSettings, VoiceSettings
from backend.core.database import get_db
from backend.core.logging_config import format_exception_short
from backend.modules.obsidian.log_writer import log_error_to_obsidian
from backend.core.voice_handler import listen_and_transcribe
from backend.core.tts_edge import generate_tts_audio
from backend.core.tts_diagnostics import preserve_tts_sample
from backend.schemas.chat_schema import ChatRequest, TTSRequest, VoicePlaybackMetric
from backend.modules.chat.chat_orchestrator import process_chat_logic
from backend.core.session_monitor import session
from backend.core.settings import get_settings


router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/voice/metrics", status_code=204)
async def voice_playback_metrics(metric: VoicePlaybackMetric):
    session.audio(metric.request_id, metric.event)
    logger.info("latency playback request_id=%s event=%s elapsed_ms=%.1f chunk_index=%s gap_ms=%s audio_duration_ms=%s audio_peak=%s",
                metric.request_id, metric.event, metric.elapsed_ms, metric.chunk_index, metric.gap_ms,
                metric.audio_duration_ms, metric.audio_peak)
    return Response(status_code=204)


@router.post("/tts")
async def tts(request: TTSRequest):
    if get_settings().voice_muted:
        return JSONResponse(status_code=409, content={"error": "Áudio mutado nas configurações."})
    if request.request_id:
        session.audio(request.request_id, "audio_prepared")
    started = perf_counter()
    audio_path = None
    try:
        logger.info("tts_text request_id=%s chunk_index=%s chars=%s text=%s",
                    request.request_id or "untracked", request.chunk_index, len(request.text),
                    json.dumps(request.text, ensure_ascii=False))
        logger.debug("/tts usando Edge TTS")

        audio_path = await generate_tts_audio(request.text)
        audio_bytes = Path(audio_path).read_bytes()
        diagnostic_path = preserve_tts_sample(audio_bytes)
        if diagnostic_path:
            logger.info("tts_debug request_id=%s chunk_index=%s original_audio=%s",
                        request.request_id or "untracked", request.chunk_index, diagnostic_path)

        logger.info("tts_audio request_id=%s chunk_index=%s bytes=%s",
                    request.request_id or "untracked", request.chunk_index, len(audio_bytes))

        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={"Server-Timing": f"tts;dur={(perf_counter() - started) * 1000:.1f}"},
        )

    except Exception as e:
        logger.error("Edge TTS indisponível: %s", format_exception_short(e))

        try:
            log_error_to_obsidian(
                error=str(e),
                context="/tts edge-tts",
                user_message=request.text,
            )
        except Exception as log_exc:
            logger.warning("Erro ao registrar erro de TTS no Obsidian: %s", log_exc)

        return JSONResponse(
            status_code=503,
            content={"error": "Serviço de voz temporariamente indisponível."},
        )
    finally:
        logger.info("latency tts request_id=%s chunk_index=%s tts_ms=%.1f",
                    request.request_id or "untracked", request.chunk_index,
                    (perf_counter() - started) * 1000)
        if audio_path:
            Path(audio_path).unlink(missing_ok=True)

@router.post("/voice/transcribe")
async def voice_transcribe(duration: int = 6):
    started = perf_counter()
    try:
        user_text = await run_in_threadpool(listen_and_transcribe, duration)

        if not user_text:
            return {
                "text": "",
                "error": "Não ouvi nada.",
            }

        if user_text.startswith("Erro:"):
            return {
                "text": "",
                "error": user_text,
            }

        return {"text": user_text, "timings": {"capture_and_transcription_ms": round((perf_counter() - started) * 1000, 1)}}

    except Exception as e:
        logger.error("Erro em /voice/transcribe: %s", format_exception_short(e))

        try:
            log_error_to_obsidian(
                error=str(e),
                context="/voice/transcribe",
            )
        except Exception as log_exc:
            logger.warning("Erro ao registrar falha de transcrição no Obsidian: %s", log_exc)

        return {
            "text": "",
            "error": str(e),
        }

@router.post("/voice/transcribe-file")
async def voice_transcribe_file(audio: UploadFile = File(...)):
    started = perf_counter()

    audio_bytes = await audio.read()

    if not audio_bytes:
        return {
            "text": "",
            "error": "Áudio vazio.",
        }

    suffix = Path(audio.filename or "audio.webm").suffix or ".webm"
    temp_path = None

    try:
        provider_config = ProviderSettings()
        voice_config = VoiceSettings()

        if provider_config.openai_api_key is None:
            return {
                "text": "",
                "error": "Chave da OpenAI não configurada.",
            }

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:
            temp_file.write(audio_bytes)
            temp_path = temp_file.name

        async with AsyncOpenAI(
            api_key=provider_config.openai_api_key.get_secret_value(),
            http_client=httpx.AsyncClient(trust_env=False),
        ) as client:

            with open(temp_path, "rb") as audio_file:
                transcription = await client.audio.transcriptions.create(
                    model=voice_config.openai_transcribe_model,
                    file=audio_file,
                    language="pt",
                )

        return {
            "text": transcription.text.strip(),
            "timings": {
                "transcription_ms": round(
                    (perf_counter() - started) * 1000, 1
                )
            }
        }

    except Exception as e:
        logger.error(
            "Erro em /voice/transcribe-file: %s",
            type(e).__name__
        )

        try:
            log_error_to_obsidian(
                error=type(e).__name__,
                context="/voice/transcribe-file",
                user_message=audio.filename,
            )
        except Exception as log_exc:
            logger.warning(
                "Erro ao registrar falha de arquivo no Obsidian: %s",
                type(log_exc).__name__
            )

        return {
            "text": "",
            "error": "Não foi possível transcrever o áudio.",
        }

    finally:
        logger.info(
            "latency transcription_ms=%.1f",
            (perf_counter() - started) * 1000
        )

        if temp_path:
            try:
                Path(temp_path).unlink(missing_ok=True)
            except OSError:
                pass

@router.post("/voice/chat")
async def voice_chat(duration: int = 5, db: Session = Depends(get_db)):
    try:
        user_text = await run_in_threadpool(listen_and_transcribe, duration)

        if not user_text or user_text.startswith("Erro:"):
            return {
                "error": user_text or "Não ouvi nada.",
            }

        request = ChatRequest(
            message=user_text,
            voice_mode=True,
        )

        response = await process_chat_logic(request, db)

        return {
            "user_text": user_text,
            "response": response.get("response", ""),
            "speech_response": response.get(
                "speech_response",
                response.get("response", ""),
            ),
            "spoken": False,
        }

    except Exception as e:
        logger.error("Erro em /voice/chat: %s", format_exception_short(e))

        try:
            log_error_to_obsidian(
                error=str(e),
                context="/voice/chat",
            )
        except Exception as log_exc:
            logger.warning("Erro ao registrar falha de voice chat no Obsidian: %s", log_exc)

        return {"error": str(e)}
