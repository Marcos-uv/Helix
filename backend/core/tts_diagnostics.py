"""Keep a bounded local sample of original TTS files for playback diagnosis."""
import logging
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4

logger = logging.getLogger(__name__)
DEBUG_DIR = Path(__file__).resolve().parents[2] / "logs" / "tts_debug"
_lock = Lock()


def preserve_tts_sample(audio: bytes) -> Path | None:
    if os.getenv("HELIX_TTS_DEBUG_AUDIO", "true").lower() in {"0", "false", "off"}:
        return None
    try:
        with _lock:
            DEBUG_DIR.mkdir(parents=True, exist_ok=True)
            destination = DEBUG_DIR / f"tts_{uuid4().hex}.mp3"
            destination.write_bytes(audio)
            samples = sorted(DEBUG_DIR.glob("tts_*.mp3"), key=lambda path: path.stat().st_mtime_ns)
            for sample in samples[:-20]:
                sample.unlink(missing_ok=True)
            return destination
    except OSError as exc:
        logger.warning("Não foi possível preservar amostra de TTS: %s", exc)
        return None
