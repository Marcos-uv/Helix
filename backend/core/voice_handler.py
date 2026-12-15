import logging
import threading
import queue
import speech_recognition as sr

from backend.core.voice_control import stop_epoch, interrupted, report_local
from backend.core.settings import get_settings
from backend.core.config import VoiceSettings


logger = logging.getLogger(__name__)
recognizer = sr.Recognizer()
_speech_lock = threading.Lock()
_speech_queue = queue.Queue()
_speech_worker = None


# =========================
#  FUNÇÃO PRINCIPAL DE FALA
# =========================
def _run_local_speech(text: str, epoch=None) -> None:
    epoch = stop_epoch() if epoch is None else epoch

    if interrupted(epoch):
        return

    if not VoiceSettings().edge_tts_enabled:
        return

    from backend.core.local_speech import speak_chunks

    speak_chunks(text, epoch=epoch)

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
