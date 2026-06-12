from pathlib import Path

from backend.modules.obsidian.obsidian_config import (
    HELIX_BRAIN_DIR,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.file_utils import sanitize_filename
from backend.modules.obsidian.note_templates import (
    append_index_link,
    create_or_update_note,
    generate_note_title,
)


def save_decision_note(content: str, importance: int = 5) -> Path:
    title = generate_note_title(content, "technical_decision")

    related = [
        "Memória Principal",
        "Arquitetura do Helix",
        "Decisões Técnicas",
    ]

    note_path = create_or_update_note(
        folder=HELIX_BRAIN_DIR / "Decisoes",
        title=title,
        content=content,
        note_type="decision",
        category="technical_decision",
        importance=importance,
        related=related,
    )

    append_index_link(
        index_path=HELIX_BRAIN_DIR / "Decisões Técnicas.md",
        note_title=note_path.stem,
        description=content,
    )

    append_index_link(
        index_path=HELIX_BRAIN_DIR / "Memória Principal.md",
        note_title=note_path.stem,
        description=content,
    )

    return note_path


def save_system_rule_note(content: str, importance: int = 5) -> Path:
    title = generate_note_title(content, "system_rule")

    related = [
        "Regras do Sistema",
        "Memória Principal",
    ]

    note_path = create_or_update_note(
        folder=HELIX_BRAIN_DIR / "Regras",
        title=title,
        content=content,
        note_type="system_rule",
        category="safety",
        importance=importance,
        related=related,
    )

    append_index_link(
        index_path=HELIX_BRAIN_DIR / "Regras do Sistema.md",
        note_title=note_path.stem,
        description=content,
    )

    append_index_link(
        index_path=HELIX_BRAIN_DIR / "Memória Principal.md",
        note_title=note_path.stem,
        description=content,
    )

    return note_path


def save_memory_to_obsidian(
    content: str,
    category: str,
    owner_type: str,
    importance: int,
) -> Path | None:
    ensure_obsidian_structure()

    if category == "technical_decision":
        return save_decision_note(content, importance)

    if category == "system_rule":
        return save_system_rule_note(content, importance)

    title = sanitize_filename(content[:80])

    related = [
        "Memória Principal",
    ]

    note_path = create_or_update_note(
        folder=HELIX_BRAIN_DIR / "Memorias",
        title=title,
        content=content,
        note_type=owner_type,
        category=category,
        importance=importance,
        related=related,
    )

    append_index_link(
        index_path=HELIX_BRAIN_DIR / "Memória Principal.md",
        note_title=note_path.stem,
        description=content,
    )

    return note_path