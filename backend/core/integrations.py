"""Explicit Twitch process control and local integration status (no network diagnostics)."""
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock
import time

import psutil

from backend.core.config import PROJECT_ROOT

TWITCH_STATE = PROJECT_ROOT / "data" / "twitch-state.json"
TWITCH_CONTROL = PROJECT_ROOT / "data" / "twitch-control.json"
_lock = Lock()
_managed = None


def twitch_epoch():
    try:
        return TWITCH_CONTROL.read_text(encoding="ascii")
    except OSError:
        return "0"


def report_twitch(connected, channel=""):
    process = psutil.Process()
    TWITCH_STATE.parent.mkdir(parents=True, exist_ok=True)
    temporary = TWITCH_STATE.with_suffix(".tmp")
    temporary.write_text(json.dumps({"pid": process.pid, "created": process.create_time(),
        "connected": connected, "channel": channel, "updated": time.time()}), encoding="utf-8")
    os.replace(temporary, TWITCH_STATE)


def twitch_status():
    try:
        state = json.loads(TWITCH_STATE.read_text(encoding="utf-8"))
        process = psutil.Process(state["pid"])
        if abs(process.create_time() - state["created"]) < .1 and time.time() - state["updated"] < 20:
            if state["connected"]:
                return {"state": "conectada", "channel": state["channel"]}
            if _managed is not None and _managed.poll() is None:
                return {"state": "iniciando", "channel": state["channel"]}
    except (OSError, ValueError, KeyError, psutil.Error):
        pass
    if _managed is not None and _managed.poll() is None:
        return {"state": "iniciando", "channel": ""}
    # Detect a manually launched listener before it has emitted a heartbeat.
    for process in psutil.process_iter(["name", "cmdline"]):
        try:
            if "python" in (process.info["name"] or "").lower() and any(
                    Path(arg).name == "twitch_chat_listener.py" for arg in process.info["cmdline"] or []):
                return {"state": "listener ativo; conexão não confirmada", "channel": ""}
        except psutil.Error:
            pass
    return {"state": "desconectada", "channel": ""}


def connect_twitch():
    global _managed
    with _lock:
        if twitch_status()["state"] != "desconectada":
            return twitch_status()
        environment = os.environ.copy()
        environment["PYTHONUTF8"] = "1"
        environment["PYTHONUNBUFFERED"] = "1"
        _managed = subprocess.Popen([sys.executable, str(PROJECT_ROOT / "scripts" / "twitch_chat_listener.py")],
            cwd=PROJECT_ROOT, env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        from threading import Thread
        from backend.core.session_monitor import session
        process = _managed
        def capture():
            for line in process.stdout:
                session.add("INFO", "twitch", line.rstrip())
            process.stdout.close()
            if process.wait():
                session.add("ERROR", "twitch", "Listener encerrado; confira a configuração e as permissões do token.")
        Thread(target=capture, daemon=True).start()
        session.add("INFO", "twitch", "Início do listener solicitado pelo painel.")
        return {"state": "iniciando", "channel": ""}


def disconnect_twitch():
    with _lock:
        TWITCH_CONTROL.parent.mkdir(parents=True, exist_ok=True)
        TWITCH_CONTROL.write_text(str(time.time_ns()), encoding="ascii")
        if _managed is not None and _managed.poll() is None and twitch_status()["state"] == "iniciando":
            _managed.terminate()
    return {"state": "desconexão solicitada", "channel": ""}


def shutdown_managed_twitch():
    # A listener launched separately belongs to the user, not to this backend.
    if _managed is None or _managed.poll() is not None:
        return
    disconnect_twitch()
    try:
        _managed.wait(timeout=2)
    except subprocess.TimeoutExpired:
        _managed.terminate()
        try:
            _managed.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _managed.kill()
            _managed.wait(timeout=2)
