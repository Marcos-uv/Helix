import re
from pathlib import Path


def sanitize_filename(title: str) -> str:
    title = title.strip()
    title = re.sub(r'[\\/:*?"<>|]', "", title)
    title = re.sub(r"\s+", " ", title)
    return title[:120]


def append_to_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "a", encoding="utf-8") as file:
        file.write(content)


def write_file_if_missing(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        with open(path, "w", encoding="utf-8") as file:
            file.write(content)


def read_text_file(path: Path, max_chars: int = 1200) -> str:
    try:
        text = path.read_text(encoding="utf-8")
        return text[:max_chars]
    except Exception:
        return ""