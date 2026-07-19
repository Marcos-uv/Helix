from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path


def sanitize_filename(title: str) -> str:
    title = title.strip()
    title = re.sub(r'[\\/:*?"<>|]', "", title)
    title = re.sub(r"\s+", " ", title)

    return title[:120]


def append_to_file(path: Path, content: str) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "a",
        encoding="utf-8",
        newline="\n",
    ) as file:
        file.write(content)


def write_file_if_missing(path: Path, content: str) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if path.exists():
        return

    atomic_write_text(
        path=path,
        content=content,
    )


def atomic_write_text(path: Path, content: str) -> None:
    """
    Escreve o conteúdo em um arquivo temporário e depois substitui
    o destino.

    Isso reduz o risco de deixar um Markdown parcialmente escrito
    caso o processo falhe durante a gravação.
    """
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path: Path | None = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            delete=False,
            dir=path.parent,
            prefix=f".{path.stem}-",
            suffix=".tmp",
        ) as temporary_file:
            temporary_file.write(content)
            temporary_file.flush()
            os.fsync(temporary_file.fileno())

            temporary_path = Path(temporary_file.name)

        os.replace(
            temporary_path,
            path,
        )

    except Exception:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink(missing_ok=True)

        raise


def read_text_file(
    path: Path,
    max_chars: int = 1200,
) -> str:
    try:
        text = path.read_text(encoding="utf-8")
        return text[:max_chars]

    except (OSError, UnicodeError):
        return ""