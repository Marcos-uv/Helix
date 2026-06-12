from datetime import datetime
from pathlib import Path

from backend.modules.obsidian.obsidian_config import ensure_obsidian_structure
from backend.modules.obsidian.file_utils import (
    append_to_file,
    sanitize_filename,
    write_file_if_missing,
)


def generate_note_title(content: str, category: str) -> str:
    text = content.strip()
    lower = text.lower()

    if category == "technical_decision":
        if ("postgres" in lower and "memória" in lower) or (
            "postgres" in lower and "memoria" in lower
        ):
            return "PostgreSQL como memória principal"

        if "obsidian" in lower and ("cérebro" in lower or "cerebro" in lower):
            return "Obsidian como cérebro organizado do Helix"

        if "frontend" in lower:
            return "Reconstrução do frontend do Helix"

        if "backend" in lower:
            return "Decisão sobre backend do Helix"

        clean = text
        clean = clean.replace("Decisão técnica:", "").strip()
        clean = clean.replace("O Helix usará", "").strip()
        clean = clean.replace("O Helix vai usar", "").strip()

        return sanitize_filename(clean[:80])

    if category == "system_rule":
        if "apagar" in lower and "arquivo" in lower:
            return "Confirmar antes de apagar arquivos"

        if "comando" in lower and (
            "confirmação" in lower or "confirmacao" in lower
        ):
            return "Confirmação para comandos sensíveis"

        clean = text
        clean = clean.replace("Regra do Helix:", "").strip()

        return sanitize_filename(clean[:80])

    if category == "user_preference":
        clean = text.replace("Preferência do usuário:", "").strip()
        return sanitize_filename(f"Preferência - {clean[:60]}")

    return sanitize_filename(text[:80])


def build_yaml(
    note_type: str,
    category: str,
    importance: int,
    source: str = "helix",
    status: str = "active",
    related: list[str] | None = None,
) -> str:
    created = datetime.now().strftime("%Y-%m-%d")

    related = related or []

    yaml = [
        "---",
        f"type: {note_type}",
        f"category: {category}",
        f"importance: {importance}",
        f"status: {status}",
        f"source: {source}",
        f"created: {created}",
    ]

    if related:
        yaml.append("related:")
        for item in related:
            yaml.append(f'  - "[[{item}]]"')

    yaml.append("---")

    return "\n".join(yaml)


def build_related_section(related: list[str]) -> str:
    if not related:
        return ""

    links = "\n".join([f"- [[{item}]]" for item in related])

    return f"""
## Relacionado

{links}
"""


def create_or_update_note(
    folder: Path,
    title: str,
    content: str,
    note_type: str,
    category: str,
    importance: int,
    related: list[str] | None = None,
) -> Path:
    ensure_obsidian_structure()

    safe_title = sanitize_filename(title)
    note_path = folder / f"{safe_title}.md"

    related = related or []

    yaml = build_yaml(
        note_type=note_type,
        category=category,
        importance=importance,
        related=related,
    )

    related_section = build_related_section(related)

    note_content = f"""{yaml}

# {safe_title}

{content.strip()}

{related_section}
"""

    write_file_if_missing(note_path, note_content)

    return note_path


def append_index_link(
    index_path: Path,
    note_title: str,
    description: str,
) -> None:
    ensure_obsidian_structure()

    today = datetime.now().strftime("%Y-%m-%d")
    line = f"\n- {today} — [[{note_title}]] — {description.strip()}\n"

    if index_path.exists():
        current = index_path.read_text(encoding="utf-8")

        if f"[[{note_title}]]" in current:
            return

    append_to_file(index_path, line)