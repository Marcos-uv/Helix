"""Shared audio controls for backend, browser and the separate Twitch process."""
import json
import os
from pathlib import Path
import tempfile
from time import time_ns
from threading import Lock

import psutil

from backend.core.settings import ROOT, get_settings

CONTROL_PATH = ROOT / "data" / "voice-control.json"
STATE_DIR = ROOT / "data" / "voice-state"
_state_lock = Lock()
_local_state = "ocioso"


def stop_epoch():
    try:
        return json.loads(CONTROL_PATH.read_text(encoding="utf-8"))["epoch"]
    except (OSError, ValueError, KeyError):
        return 0


def stop_audio():
    epoch = time_ns()
    CONTROL_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=CONTROL_PATH.parent, delete=False) as file:
            temporary = Path(file.name)
            json.dump({"epoch": epoch}, file)
        os.replace(temporary, CONTROL_PATH)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return epoch


def voice_state():
    settings = get_settings()
    # Send as text: nanosecond counters exceed JavaScript's integer precision.
    return {"voice_muted": settings.voice_muted, "voice_volume": settings.voice_volume,
            "stop_epoch": str(stop_epoch())}


def interrupted(epoch):
    return get_settings().voice_muted or stop_epoch() != epoch


def report_local(state, pending=0):
    global _local_state
    try:
        with _state_lock:
            _local_state = state or (_local_state if _local_state != "ocioso" else "aguardando")
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            process = psutil.Process()
            path = STATE_DIR / f"{process.pid}.json"
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps({"pid": process.pid, "created": process.create_time(),
                                            "state": _local_state, "pending": pending}), encoding="utf-8")
            os.replace(temporary, path)
    except OSError:
        pass


def local_queue():
    items = []
    for path in STATE_DIR.glob("*.json"):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
            if abs(psutil.Process(item["pid"]).create_time() - item["created"]) < .1:
                items.append(item)
        except (OSError, ValueError, KeyError, psutil.Error):
            pass
    return items
