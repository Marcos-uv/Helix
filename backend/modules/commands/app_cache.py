import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from backend.modules.commands.command_config import (
    KNOWN_APPS_CACHE_PATH,
    KNOWN_APP_IGNORED_PATH_KEYWORDS,
    LEADING_TARGET_WORDS,
)


def normalize_app_lookup(value: str) -> str:
    if not value:
        return ""

    value = value.lower().strip()
    value = value.replace(".exe", "")
    value = value.replace(".lnk", "")
    value = value.replace("-", " ")
    value = value.replace("_", " ")
    value = re.sub(r"[^a-z0-9áàâãéèêíïóôõöúçñ\s]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()

    words = value.split()

    while words and words[0] in LEADING_TARGET_WORDS:
        words.pop(0)

    return " ".join(words).strip()


def load_known_apps_cache() -> list[dict]:
    if not KNOWN_APPS_CACHE_PATH.exists():
        return []

    try:
        payload = json.loads(KNOWN_APPS_CACHE_PATH.read_text(encoding="utf-8"))

        if isinstance(payload, list):
            return payload

        return []
    except Exception as exc:
        print(f"Erro ao carregar known_apps.json: {exc}")
        return []


def is_bad_known_app_path(exe_path: str | None) -> bool:
    if not exe_path:
        return True

    text = exe_path.lower()
    name = Path(exe_path).stem.lower()

    if any(keyword in name for keyword in KNOWN_APP_IGNORED_PATH_KEYWORDS):
        return True

    if any(part in text for part in ["\\temp\\", "/temp/", "\\cache\\", "/cache/"]):
        return True

    return False


def find_known_app_in_cache(name: str) -> dict | None:
    query = normalize_app_lookup(name)

    if not query:
        return None

    apps = load_known_apps_cache()

    best_app = None
    best_score = 0

    for app in apps:
        if not app.get("is_active", True):
            continue

        exe_path = app.get("exe_path")

        if is_bad_known_app_path(exe_path):
            continue

        candidates = set()
        candidates.add(normalize_app_lookup(app.get("name", "")))
        candidates.add(normalize_app_lookup(app.get("normalized_name", "")))

        for alias in app.get("aliases", []) or []:
            candidates.add(normalize_app_lookup(alias))

        score = 0

        for candidate in candidates:
            if not candidate:
                continue

            if query == candidate:
                score = max(score, 100)
            elif query in candidate:
                score = max(score, 85)
            elif candidate in query:
                score = max(score, 75)
            else:
                similarity = SequenceMatcher(None, query, candidate).ratio()

                if similarity >= 0.82:
                    score = max(score, int(similarity * 100))

        source = (app.get("source") or "").lower()
        path_suffix = Path(exe_path).suffix.lower() if exe_path else ""

        if source == "start_menu":
            score += 10

        if path_suffix == ".lnk":
            score += 8

        if app.get("process_name"):
            score += 3

        if score > best_score:
            best_score = score
            best_app = app

    if best_score < 75:
        return None

    return best_app