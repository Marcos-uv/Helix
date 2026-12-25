from __future__ import annotations

import re

from backend.modules.commands.obsidian_commands import (
    create_obsidian_markdown_note,
    open_obsidian_note,
)


def is_create_obsidian_note_question(message: str) -> bool:
    text = message.lower().strip()

    keywords = [
        "crie uma nota no obsidian",
        "criar uma nota no obsidian",
        "cria uma nota no obsidian",
        "crie nota no obsidian",
        "criar nota no obsidian",
        "salve uma nota no obsidian",
        "salvar uma nota no obsidian",
    ]

    return any(keyword in text for keyword in keywords)


def extract_obsidian_note_data(message: str) -> dict:
    text = message.strip()

    title = None
    content = None

    title_patterns = [
        r'chamada\s+"([^"]+)"',
        r"chamada\s+'([^']+)'",
        r'chamado\s+"([^"]+)"',
        r"chamado\s+'([^']+)'",
        r'título\s+"([^"]+)"',
        r"título\s+'([^']+)'",
        r'titulo\s+"([^"]+)"',
        r"titulo\s+'([^']+)'",
    ]

    for pattern in title_patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if match:
            title = match.group(1).strip()
            break

    content_patterns = [
        r"com o seguinte conteúdo:\s*(.+)$",
        r"com o seguinte conteudo:\s*(.+)$",
        r"conteúdo:\s*(.+)$",
        r"conteudo:\s*(.+)$",
    ]

    for pattern in content_patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if match:
            content = match.group(1).strip()
            break

    return {
        "title": title,
        "content": content,
    }


def build_create_obsidian_note_response(user_message: str) -> str:
    from backend.core.settings import get_settings
    if not get_settings().obsidian_enabled:
        return "A integração com o Obsidian está pausada nas configurações."
    note_data = extract_obsidian_note_data(user_message)

    title = note_data.get("title")
    content = note_data.get("content")

    if not title:
        return (
            "Consigo criar a nota no Obsidian, mas não encontrei o título.\n\n"
            "Use assim:\n"
            '`crie uma nota no Obsidian chamada "Nome da nota" com o seguinte conteúdo: ...`'
        )

    if not content:
        return (
            f"Encontrei o título `{title}`, mas não encontrei o conteúdo da nota.\n\n"
            "Use assim:\n"
            '`com o seguinte conteúdo: ...`'
        )

    markdown = content.strip()

    note_path = create_obsidian_markdown_note(title, markdown)

    try:
        open_obsidian_note(note_path)

    except Exception as exc:
        print(f"Não consegui abrir a nota no Obsidian automaticamente: {exc}")

    return (
        "Nota criada com sucesso no Obsidian.\n\n"
        f"- **Título:** {title}\n"
        f"- **Caminho:** `{note_path}`\n\n"
        "Conteúdo salvo em Markdown. Dessa vez sem o Dev Scanner querer bancar o xerife."
    )
