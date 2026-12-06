import os
import logging
import tempfile
import threading
import asyncio
import time
import queue
from pathlib import Path

import pyttsx3
import speech_recognition as sr

from backend.core.tts_edge import generate_tts_audio
from backend.core.voice_control import stop_epoch, interrupted, report_local
from backend.core.settings import get_settings


logger = logging.getLogger(__name__)
recognizer = sr.Recognizer()
_speech_lock = threading.Lock()
_speech_queue = queue.Queue()
_speech_worker = None
_speech_context = threading.local()

_coqui_tts = None


# =========================
#  LOAD .ENV MANUAL
# =========================
def _load_dotenv() -> None:
    env_path = Path(__file__).resolve().parents[2] / ".env"

    if not env_path.exists():
        logger.debug(".env não encontrado em %s", env_path)
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def _env_enabled(name: str, default: bool = True) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "sim", "on"}


# =========================
#  PLAYER DE ÁUDIO
# =========================
def _play_audio_file(audio_path: str) -> bool:
    from backend.core.local_speech import LocalAudioPlayer
    epoch = getattr(_speech_context, "epoch", stop_epoch())
    if interrupted(epoch):
        return False
    with LocalAudioPlayer() as player:
        return player.play(Path(audio_path), 0, lambda: report_local("falando"),
                           should_stop=lambda: interrupted(epoch))

# =========================
#  EDGE TTS
# =========================
def _speak_with_edge_tts(text: str) -> bool:
    _load_dotenv()

    if not _env_enabled("EDGE_TTS_ENABLED", True):
        logger.debug("Edge TTS desativado pelo .env")
        return False

    clean_text = " ".join(str(text).split())

    if not clean_text:
        return False

    try:
        audio_path = asyncio.run(generate_tts_audio(clean_text))

        if not audio_path or not Path(audio_path).exists():
            logger.error("Edge TTS não gerou arquivo de áudio")
            return False

        played = _play_audio_file(str(audio_path))

        try:
            Path(audio_path).unlink(missing_ok=True)
        except OSError:
            pass

        if not played:
            return False

        logger.debug("Voz usada: Edge TTS")
        return True

    except Exception as e:
        logger.error("Erro no Edge TTS: %s", e)
        return False

# =========================
#  COQUI TTS OFFLINE
# =========================
def _get_coqui_tts():
    global _coqui_tts

    if _coqui_tts is not None:
        return _coqui_tts

    from TTS.api import TTS

    model_name = os.getenv("COQUI_MODEL", "tts_models/pt/cv/vits")

    logger.info("Carregando Coqui TTS: %s", model_name)
    _coqui_tts = TTS(model_name=model_name, progress_bar=False)
    logger.info("Coqui TTS carregado")

    return _coqui_tts


def _speak_with_coqui(text: str) -> bool:
    _load_dotenv()

    if not _env_enabled("COQUI_ENABLED", False):
        logger.debug("Coqui desativado pelo .env")
        return False

    clean_text = " ".join(str(text).split())

    if not clean_text:
        return False

    try:
        tts = _get_coqui_tts()

        audio_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        audio_file.close()

        tts.tts_to_file(
            text=clean_text,
            file_path=audio_file.name,
        )

        _play_audio_file(audio_file.name)

        try:
            Path(audio_file.name).unlink(missing_ok=True)
        except OSError:
            pass

        logger.debug("Voz usada: Coqui TTS")
        return True

    except Exception as e:
        logger.error("Erro no Coqui TTS: %s", e)
        return False


# =========================
#  PYTTSX3 FALLBACK FINAL
# =========================
def _get_tts_engine():
    engine = pyttsx3.init()
    engine.setProperty("rate", 185)
    engine.setProperty("volume", get_settings().voice_volume)

    for voice in engine.getProperty("voices"):
        voice_text = f"{voice.name} {voice.id}".lower()

        if (
            "brazil" in voice_text
            or "brasil" in voice_text
            or "portuguese" in voice_text
            or "pt-br" in voice_text
            or "pt" in voice_text
        ):
            engine.setProperty("voice", voice.id)
            break

    return engine


def _speak_with_pyttsx3(text: str) -> None:
    epoch = getattr(_speech_context, "epoch", stop_epoch())
    if interrupted(epoch):
        return
    engine = _get_tts_engine()
    try:
        report_local("falando")
        engine.say(text)
        engine.startLoop(False)
        while engine.isBusy():
            if interrupted(epoch):
                engine.stop()
                break
            engine.iterate()
            time.sleep(.03)
        engine.endLoop()
    finally:
        engine.stop()

# =========================
#  FUNÇÃO PRINCIPAL DE FALA
# =========================
def _run_local_speech(text: str, epoch=None) -> None:
    _load_dotenv()
    epoch = stop_epoch() if epoch is None else epoch
    _speech_context.epoch = epoch
    if interrupted(epoch):
        return

    def fallback(chunk):
        if interrupted(epoch):
            return
        if not _speak_with_coqui(chunk):
            _speak_with_pyttsx3(chunk)

    if _env_enabled("EDGE_TTS_ENABLED", True):
        from backend.core.local_speech import speak_chunks
        speak_chunks(text, fallback, epoch=epoch)
    else:
        fallback(text)


def _drain_speech_queue():
    while True:
        text, epoch = _speech_queue.get()
        try:
            if not interrupted(epoch):
                _run_local_speech(text, epoch)
        except Exception as exc:
            # Never replay the entire response after partially spoken chunks.
            logger.error("Erro geral no TTS: %s", exc)
        finally:
            _speech_queue.task_done()
            report_local("ocioso", _speech_queue.qsize())


def speak_text(text: str) -> None:
    global _speech_worker
    clean_text = " ".join(str(text).split())

    if not clean_text:
        return

    logger.debug("Texto enviado ao TTS (%s caracteres)", len(clean_text))
    if get_settings().voice_muted:
        return

    with _speech_lock:
        _speech_queue.put((clean_text, stop_epoch()))
        report_local(None, _speech_queue.qsize())
        if _speech_worker is None or not _speech_worker.is_alive():
            _speech_worker = threading.Thread(target=_drain_speech_queue, daemon=True)
            _speech_worker.start()


# =========================
#  STT MICROFONE
# =========================
def listen_and_transcribe(duration: int = 5) -> str:
    try:
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.6
        recognizer.non_speaking_duration = 0.35

        with sr.Microphone() as source:
            logger.debug("Captura de voz iniciada")
            recognizer.adjust_for_ambient_noise(source, duration=0.4)

            audio = recognizer.listen(
                source,
                timeout=duration,
                phrase_time_limit=duration,
            )

        text = recognizer.recognize_google(audio, language="pt-BR")
        logger.debug("Transcrição capturada (%s caracteres)", len(text))
        return text

    except sr.WaitTimeoutError:
        return "Não ouvi nada"

    except sr.UnknownValueError:
        return "Não entendi o áudio"

    except Exception as e:
        return f"Erro: {str(e)}"


# =========================
#  STT ARQUIVO DE ÁUDIO
# =========================
def transcribe_audio_file(file_path: str) -> str:
    try:
        with sr.AudioFile(file_path) as source:
            audio = recognizer.record(source)

        text = recognizer.recognize_google(audio, language="pt-BR")
        logger.debug("Arquivo transcrito (%s caracteres)", len(text))
        return text

    except sr.UnknownValueError:
        return "Não entendi o áudio"

    except Exception as e:
        return f"Erro: {str(e)}"
