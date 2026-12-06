"""Current backend session, bounded redacted logs and usage counters."""
from collections import deque
from datetime import datetime, timezone
import logging
import os
from pathlib import Path
import re
from threading import RLock
from time import monotonic
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]


def redact(text):
    secrets = dict(os.environ)
    try:
        for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                secrets[key.strip()] = value.strip().strip('"').strip("'")
    except OSError:
        pass
    for key, value in secrets.items():
        if len(value) >= 4 and (any(word in key.upper() for word in ("TOKEN", "SECRET", "PASSWORD", "API_KEY")) or key == "DATABASE_URL"):
            text = text.replace(value, "[oculto]")
    text = re.sub(r"(?i)(?:postgres(?:ql)?://)[^\s\"']+", "[conexão do banco oculta]", text)
    text = re.sub(r"(?i)(?:oauth:|Bearer\s+|sk-)[A-Za-z0-9_.-]+", "[credencial oculta]", text)
    return text


class SessionMonitor:
    def __init__(self):
        self.id = uuid4().hex
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.started = monotonic()
        self.lock = RLock()
        self.entries = deque(maxlen=1500)
        self.requests = self.failures = self.input_tokens = self.output_tokens = self.reasoning_tokens = 0
        self.latencies = deque(maxlen=200)
        self.web_audio = {}
        self.sequence = 0

    def add(self, level, component, message):
        with self.lock:
            self.sequence += 1
            self.entries.append({"id": self.sequence, "time": datetime.now(timezone.utc).isoformat(),
                "level": level, "component": component, "message": redact(str(message))[:12000]})

    def chat(self, trace, failed):
        with self.lock:
            self.requests += 1
            self.failures += int(failed)
            self.input_tokens += trace.get("input_tokens") or 0
            self.output_tokens += trace.get("output_tokens") or 0
            self.reasoning_tokens += trace.get("reasoning_tokens") or 0
            self.latencies.append(trace.get("total_ms", 0))

    def audio(self, request_id, event):
        with self.lock:
            if event in {"completed", "cancelled"}:
                self.web_audio.pop(request_id, None)
            else:
                previous = self.web_audio.get(request_id, ("preparando", 0))[0]
                self.web_audio[request_id] = ("falando" if event in {"first_audio", "chunk_started"} else previous, monotonic())

    def summary(self):
        with self.lock:
            self.web_audio = {key: value for key, value in self.web_audio.items() if monotonic() - value[1] < 180}
            return {"session_id": self.id, "started_at": self.started_at, "uptime_seconds": round(monotonic() - self.started),
                "messages": self.requests, "errors": self.failures, "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens, "reasoning_tokens": self.reasoning_tokens,
                "average_response_ms": round(sum(self.latencies) / len(self.latencies)) if self.latencies else 0,
                "web_audio": [{"state": value[0]} for value in self.web_audio.values()]}

    def logs(self, level="", query="", limit=400):
        with self.lock:
            return [entry.copy() for entry in self.entries if (not level or entry["level"] == level)
                    and query.casefold() in (entry["component"] + " " + entry["message"]).casefold()][-limit:]


session = SessionMonitor()


class SessionLogHandler(logging.Handler):
    def emit(self, record):
        if record.name == "uvicorn.access":
            return
        try:
            message = record.getMessage()
            if record.exc_info:
                message += "\n" + logging.Formatter().formatException(record.exc_info)
            session.add(record.levelname, record.name, message)
        except Exception:
            pass  # Logging must never break the application.
