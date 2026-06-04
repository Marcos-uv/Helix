from __future__ import annotations

import re
from pathlib import Path

from backend.modules.project_context.project_config import (
    IGNORED_DIRS,
    IGNORED_FILE_NAMES,
    IMPORTANT_FILE_NAMES,
    TEXT_EXTENSIONS,
)


def normalize_text(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"\s+", " ", value)
    return value


def extract_windows_path(message: str) -> str | None:
    """Extrai caminhos Windows do texto, ex: D:\\Helix ou D:/Helix."""
    patterns = [
        r"[a-zA-Z]:\\[^\n\r<>|?*]+",
        r"[a-zA-Z]:/[^\n\r<>|?*]+",
    ]

    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            path = match.group(0).strip().strip('"').strip("'")
            return path

    return None


def safe_resolve_path(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def is_ignored_dir(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}
    return any(ignored.lower() in parts for ignored in IGNORED_DIRS)


def is_sensitive_file(path: Path) -> bool:
    name = path.name.lower()

    if name in {item.lower() for item in IGNORED_FILE_NAMES}:
        return True

    if name.startswith(".env") and name != ".env.example":
        return True

    secret_keywords = [
        "secret",
        "credential",
        "credentials",
        "token",
        "apikey",
        "api_key",
        "private_key",
        "password",
    ]

    return any(keyword in name for keyword in secret_keywords)


def is_text_like_file(path: Path) -> bool:
    if path.name in IMPORTANT_FILE_NAMES:
        return True

    suffix = path.suffix.lower()

    if suffix in TEXT_EXTENSIONS:
        return True

    if path.name.lower() in {"dockerfile", "makefile", "license"}:
        return True

    return False