from __future__ import annotations

import json
from pathlib import Path

from backend.models.library import LibraryEntry
from backend.modules.obsidian.file_utils import (
    atomic_write_text,
    sanitize_filename,
)
from backend.modules.obsidian.obsidian_config import (
    HELIX_BRAIN_DIR,
    HELIX_LIBRARY_PUBLISHED_DIR,
    LIBRARY_CATEGORY_FOLDERS,
    ensure_obsidian_structure,
)


class ObsidianPublishError(RuntimeError):
    """Falha ao publicar uma entrada da biblioteca no Obsidian."""


def resolve_category_folder(category: str) -> Path:
    normalized_category = category.strip().lower()

    return LIBRARY_CATEGORY_FOLDERS.get(
        normalized_category,
        HELIX_LIBRARY_PUBLISHED_DIR / "General",
    )


def resolve_entry_destination(entry: LibraryEntry) -> Path:
    """
    Calcula um destino estável e sempre localizado dentro do Brain.

    Se a entrada já foi publicada, reutiliza o caminho registrado.
    """
    brain_root = HELIX_BRAIN_DIR.resolve()

    if entry.obsidian_path:
        relative_path = Path(entry.obsidian_path)

        if relative_path.is_absolute():
            raise ObsidianPublishError(
                "O caminho registrado precisa ser relativo ao Helix Brain.",
            )

        destination = (
            brain_root
            / relative_path
        ).resolve()

    else:
        category_folder = resolve_category_folder(
            entry.category,
        )

        safe_title = sanitize_filename(
            entry.title,
        )

        if not safe_title:
            safe_title = f"library-entry-{entry.id}"

        filename = (
            f"{entry.id:06d} - "
            f"{safe_title}.md"
        )

        destination = (
            category_folder
            / filename
        ).resolve()

    try:
        destination.relative_to(brain_root)

    except ValueError as exc:
        raise ObsidianPublishError(
            "O destino calculado está fora do Helix Brain.",
        ) from exc

    return destination


def build_library_markdown(
    entry: LibraryEntry,
) -> str:
    source_types = sorted(
        {
            source.source_type
            for source in entry.sources
            if source.source_type
        }
    )

    frontmatter = [
        "---",
        f"helix_library_id: {entry.id}",
        f"title: {json.dumps(entry.title, ensure_ascii=False)}",
        f"category: {json.dumps(entry.category, ensure_ascii=False)}",
        'status: "published"',
        f"version: {entry.version}",
        f"confidence: {entry.confidence}",
        f"source_count: {len(entry.sources)}",
        (
            "source_types: "
            f"{json.dumps(source_types, ensure_ascii=False)}"
        ),
        (
            "created_at: "
            f"{json.dumps(entry.created_at.isoformat())}"
        ),
        (
            "updated_at: "
            f"{json.dumps(entry.updated_at.isoformat())}"
        ),
        "---",
    ]

    sections = [
        "\n".join(frontmatter),
        "",
        f"# {entry.title}",
        "",
        entry.content.strip(),
        "",
        "## Metadados da biblioteca",
        "",
        f"- Categoria: `{entry.category}`",
        f"- Confiança: `{entry.confidence}`",
        f"- Versão: `{entry.version}`",
        f"- Fontes vinculadas: `{len(entry.sources)}`",
        "",
    ]

    return "\n".join(sections)


def publish_entry_markdown(
    entry: LibraryEntry,
) -> str:
    """
    Publica ou atualiza a representação Markdown de uma entrada.

    Retorna o caminho relativo ao Helix Brain.
    """
    from backend.core.settings import get_settings
    if not get_settings().obsidian_enabled:
        raise ObsidianPublishError("A integração com o Obsidian está pausada.")
    ensure_obsidian_structure()

    destination = resolve_entry_destination(entry)
    markdown = build_library_markdown(entry)

    try:
        atomic_write_text(
            path=destination,
            content=markdown,
        )

    except OSError as exc:
        raise ObsidianPublishError(
            f"Não foi possível publicar a nota: {exc}",
        ) from exc

    return destination.relative_to(
        HELIX_BRAIN_DIR.resolve(),
    ).as_posix()
