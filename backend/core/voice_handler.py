import os
import logging
import subprocess
import tempfile
import threading
import asyncio
import queue
from pathlib import Path

import pyttsx3
import speech_recognition as sr

from backend.core.tts_edge import generate_tts_audio


logger = logging.getLogger(__name__)
recognizer = sr.Recognizer()
_speech_lock = threading.Lock()
_speech_queue = queue.Queue()
_speech_worker = None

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
    script = r"""
param(
    [string]$AudioPath
)

Add-Type -AssemblyName PresentationCore

if (-not $AudioPath) {
    Write-Error "Caminho do áudio veio vazio."
    exit 1
}

if (-not (Test-Path $AudioPath)) {
    Write-Error "Arquivo de áudio não encontrado: $AudioPath"
    exit 1
}

$player = New-Object System.Windows.Media.MediaPlayer
$uri = New-Object System.Uri($AudioPath)
$player.Open($uri)

$timeout = 0

while (-not $player.NaturalDuration.HasTimeSpan -and $timeout -lt 100) {
    Start-Sleep -Milliseconds 50
    $timeout++
}

if (-not $player.NaturalDuration.HasTimeSpan) {
    $player.Close()
    Write-Error "Não foi possível carregar a duração do áudio."
    exit 1
}

$player.Volume = 1.0
$player.Play()

$duration = $player.NaturalDuration.TimeSpan.TotalMilliseconds
Start-Sleep -Milliseconds ([int]($duration + 500))

$player.Close()
"""

    script_file = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".ps1",
        mode="w",
        encoding="utf-8",
    )

    try:
        script_file.write(script)
        script_file.close()

        result = subprocess.run(
            [
                "powershell",
                "-STA",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                script_file.name,
                audio_path,
            ],
            check=False,
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            logger.error(
                "Erro ao tocar áudio: %s",
                result.stderr.strip() or result.stdout.strip(),
            )
            return False

        return True

    finally:
        try:
            Path(script_file.name).unlink(missing_ok=True)
        except OSError:
            pass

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
    engine.setProperty("volume", 0.95)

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
    engine = _get_tts_engine()
    engine.say(text)
    engine.runAndWait()
    engine.stop()


# =========================
#  FUNÇÃO PRINCIPAL DE FALA
# =========================
def _run_local_speech(text: str) -> None:
    _load_dotenv()

    def fallback(chunk):
        if not _speak_with_coqui(chunk):
            _speak_with_pyttsx3(chunk)

    if _env_enabled("EDGE_TTS_ENABLED", True):
        from backend.core.local_speech import speak_chunks
        speak_chunks(text, fallback)
    else:
        fallback(text)


def _drain_speech_queue():
    while True:
        text = _speech_queue.get()
        try:
            _run_local_speech(text)
        except Exception as exc:
            # Never replay the entire response after partially spoken chunks.
            logger.error("Erro geral no TTS: %s", exc)
        finally:
            _speech_queue.task_done()


def speak_text(text: str) -> None:
    global _speech_worker
    clean_text = " ".join(str(text).split())

    if not clean_text:
        return

    logger.debug("Texto enviado ao TTS (%s caracteres)", len(clean_text))

    with _speech_lock:
        _speech_queue.put(clean_text)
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
