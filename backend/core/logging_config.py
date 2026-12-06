from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOGS_DIR = PROJECT_ROOT / "logs"

_POLLING_PATHS = (
    "/admin/settings/voice-state",
    "/admin/settings/overview",
    "/admin/settings/logs",
    "/system/metrics",
    "/system/metrics/live",
    "/system/detail",
    "/system/diagnostic",
    "GET /system HTTP/",
    "GET /favicon.ico HTTP/",
)


class PollingAccessFilter(logging.Filter):
    """Remove do terminal apenas o tráfego periódico do painel."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        return not any(path in message for path in _POLLING_PATHS)


def format_exception_short(exc: Exception, limit: int = 180) -> str:
    """Resume falhas externas sem despejar comandos, URLs ou payloads no terminal."""

    error_type = type(exc).__name__
    status = getattr(exc, "status", None) or getattr(exc, "status_code", None)
    message = str(getattr(exc, "message", "") or exc).strip()
    message = message.split(", url=", 1)[0]
    message = " ".join(message.split())

    parts = [error_type]
    if status is not None:
        parts.append(f"status={status}")
    if message and message != error_type:
        parts.append(message[:limit])

    return " | ".join(parts)


def _level_from_env() -> int:
    name = os.getenv("HELIX_LOG_LEVEL", "INFO").strip().upper()
    return getattr(logging, name, logging.INFO)


def configure_logging() -> None:
    """Configura logs técnicos sem transformar o terminal em um dump de debug."""

    level = _level_from_env()
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    from backend.core.session_monitor import SessionLogHandler
    if not any(isinstance(handler, SessionLogHandler) for handler in root_logger.handlers):
        root_logger.addHandler(SessionLogHandler())

    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    if not any(getattr(handler, "_helix_console_handler", False) for handler in root_logger.handlers):
        console = logging.StreamHandler()
        console.setLevel(level)
        console.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
        console._helix_console_handler = True
        root_logger.addHandler(console)

    if not any(getattr(handler, "_helix_file_handler", False) for handler in root_logger.handlers):
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )

        application_log = RotatingFileHandler(
            LOGS_DIR / "helix.log",
            maxBytes=2_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        application_log.setLevel(level)
        application_log.setFormatter(formatter)
        application_log._helix_file_handler = True
        root_logger.addHandler(application_log)

        error_log = RotatingFileHandler(
            LOGS_DIR / "errors.log",
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        error_log.setLevel(logging.WARNING)
        error_log.setFormatter(formatter)
        error_log._helix_file_handler = True
        root_logger.addHandler(error_log)

    access_logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(item, PollingAccessFilter) for item in access_logger.filters):
        access_logger.addFilter(PollingAccessFilter())

    # Bibliotecas HTTP em DEBUG geram centenas de linhas sem ajudar no uso normal.
    for logger_name in ("httpcore", "httpx", "openai._base_client"):
        logging.getLogger(logger_name).setLevel(logging.WARNING)
