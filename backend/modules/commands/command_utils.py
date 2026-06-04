import re
import subprocess
from pathlib import Path


def sanitize_filename(filename: str) -> str:
    filename = re.sub(r'[<>:"/\\|?*]', "", filename).strip()
    filename = re.sub(r"\s+", " ", filename)
    return filename[:80] or "Nota Helix"


def normalize_note_name(note_name: str) -> str:
    note_name = note_name.strip().removesuffix(".md").strip()
    return sanitize_filename(note_name).lower()


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path

    counter = 2

    while True:
        candidate = path.with_name(f"{path.stem} {counter}{path.suffix}")

        if not candidate.exists():
            return candidate

        counter += 1


def normalize_url(target: str) -> str | None:
    target = target.strip()

    if not target:
        return None

    if target.startswith(("http://", "https://")):
        return target

    if target.startswith("www.") or "." in target:
        return f"https://{target}"

    return None


def open_via_cmd_start(path_or_uri: str) -> bool:
    try:
        subprocess.Popen(
            ["cmd", "/c", "start", "", path_or_uri],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
        )
        return True
    except Exception:
        return False