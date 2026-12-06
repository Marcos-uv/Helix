from __future__ import annotations
from backend.core.obsidian_control import when_enabled

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from backend.modules.obsidian.obsidian_config import (
    HELIX_BRAIN_DIR,
    HELIX_LIBRARY_INBOX_DIR,
    HELIX_LIBRARY_PROCESSED_DIR,
    ensure_obsidian_structure,
)


class InboxNoteError(ValueError):
    """A nota da Inbox não possui conteúdo válido."""


@dataclass(slots=True)
class ParsedInboxNote:
    title: str
    content: str
    category: str
    confidence: float
    source_reference: str
    original_path: Path


@when_enabled(list)
def discover_inbox_notes() -> list[Path]:
    ensure_obsidian_structure()

    return sorted(
        path
        for path in HELIX_LIBRARY_INBOX_DIR.glob("*.md")
        if path.is_file()
    )


def _parse_frontmatter(
    text: str,
) -> tuple[dict[str, str], str]:
    lines = text.splitlines()

    if not lines or lines[0].strip() != "---":
        return {}, text

    closing_index: int | None = None

    for index, line in enumerate(
        lines[1:],
        start=1,
    ):
        if line.strip() == "---":
            closing_index = index
            break

    if closing_index is None:
        raise InboxNoteError(
            "O frontmatter foi iniciado, mas não foi encerrado.",
        )

    metadata: dict[str, str] = {}

    for line in lines[1:closing_index]:
        stripped = line.strip()

        if (
            not stripped
            or stripped.startswith("#")
            or ":" not in stripped
        ):
            continue

        key, value = stripped.split(
            ":",
            1,
        )

        metadata[key.strip().lower()] = (
            value.strip()
            .strip('"')
            .strip("'")
        )

    body = "\n".join(
        lines[closing_index + 1:]
    )

    return metadata, body


def _extract_title(
    body: str,
    fallback: str,
) -> tuple[str, str]:
    lines = body.splitlines()

    for index, line in enumerate(lines):
        stripped = line.strip()

        if stripped.startswith("# "):
            title = stripped[2:].strip()

            remaining_lines = (
                lines[:index]
                + lines[index + 1:]
            )

            return (
                title,
                "\n".join(remaining_lines).strip(),
            )

    return fallback, body.strip()


def parse_inbox_note(
    path: Path,
) -> ParsedInboxNote:
    try:
        raw_text = path.read_text(
            encoding="utf-8",
        )

    except (OSError, UnicodeError) as exc:
        raise InboxNoteError(
            f"Não foi possível ler o arquivo: {exc}",
        ) from exc

    metadata, body = _parse_frontmatter(
        raw_text,
    )

    fallback_title = (
        metadata.get("title")
        or path.stem
    )

    extracted_title, content = _extract_title(
        body=body,
        fallback=fallback_title,
    )

    title = (
        metadata.get("title")
        or extracted_title
    ).strip()

    category = (
        metadata.get("category")
        or "general"
    ).strip().lower()

    confidence_text = metadata.get(
        "confidence",
        "0.5",
    )

    try:
        confidence = float(
            confidence_text.replace(",", "."),
        )

    except ValueError as exc:
        raise InboxNoteError(
            "O campo confidence precisa ser numérico.",
        ) from exc

    if not 0 <= confidence <= 1:
        raise InboxNoteError(
            "O campo confidence precisa estar entre 0 e 1.",
        )

    if not title:
        raise InboxNoteError(
            "A nota não possui título.",
        )

    if not content.strip():
        raise InboxNoteError(
            "A nota não possui conteúdo.",
        )

    try:
        source_reference = path.resolve().relative_to(
            HELIX_BRAIN_DIR.resolve(),
        ).as_posix()

    except ValueError as exc:
        raise InboxNoteError(
            "A nota está fora do Helix Brain.",
        ) from exc

    return ParsedInboxNote(
        title=title,
        content=content.strip(),
        category=category,
        confidence=confidence,
        source_reference=source_reference,
        original_path=path,
    )


def move_note_to_processed(
    path: Path,
) -> Path:
    ensure_obsidian_structure()

    destination = (
        HELIX_LIBRARY_PROCESSED_DIR
        / path.name
    )

    if destination.exists():
        timestamp = datetime.now().strftime(
            "%Y%m%d-%H%M%S",
        )

        destination = (
            HELIX_LIBRARY_PROCESSED_DIR
            / f"{path.stem} - {timestamp}{path.suffix}"
        )

    try:
        return path.replace(destination)

    except OSError as exc:
        raise InboxNoteError(
            f"Não foi possível mover a nota: {exc}",
        ) from exc
