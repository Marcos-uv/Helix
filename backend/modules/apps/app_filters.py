from __future__ import annotations

import re
from pathlib import Path

from backend.services.app_registry_service import normalize_app_name

from backend.modules.apps.app_scan_config import (
    BAD_FOLDER_PARTS,
    BAD_NAME_KEYWORDS,
    INTERNAL_EXACT_NAMES,
    SUSPICIOUS_EXE_NAMES,
)


def clean_display_name(name: str) -> str:
    name = (name or "").strip()
    name = re.sub(r"\s+", " ", name)
    return name


def contains_bad_keyword(value: str) -> bool:
    normalized = normalize_app_name(value)
    text = value.lower()

    normalized_internal_names = {
        normalize_app_name(item)
        for item in INTERNAL_EXACT_NAMES
    }

    if normalized in normalized_internal_names:
        return True

    return any(
        keyword in text or keyword in normalized
        for keyword in BAD_NAME_KEYWORDS
    )


def is_suspicious_exe_name(path: Path) -> bool:
    name = path.name.lower()
    compact_name = name.replace("-", "").replace("_", "").replace(" ", "")

    compact_suspicious_names = {
        item.replace("-", "").replace("_", "").replace(" ", "")
        for item in SUSPICIOUS_EXE_NAMES
    }

    return name in SUSPICIOUS_EXE_NAMES or compact_name in compact_suspicious_names


def is_bad_path(path: Path) -> bool:
    parts = {part.lower() for part in path.parts}
    name = path.stem.lower()

    if name in INTERNAL_EXACT_NAMES:
        return True

    if any(part in BAD_FOLDER_PARTS for part in parts):
        return True

    return contains_bad_keyword(path.name)


def candidate_type_from_path(path: str | None, fallback: str = "app_principal") -> str:
    if not path:
        return fallback

    p = Path(path)
    name = p.name.lower()

    if any(word in name for word in ["uninstall", "uninst", "desinstalar"]):
        return "uninstaller"

    if any(word in name for word in ["update", "updater", "autoupdate"]):
        return "updater"

    if any(word in name for word in ["helper", "service", "broker"]):
        return "helper"

    if "launcher" in name:
        return "launcher"

    return fallback