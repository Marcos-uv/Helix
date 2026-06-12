from __future__ import annotations

import re

from backend.services.project_creator_service import create_gitignore


def is_create_gitignore_question(message: str) -> bool:
    text = message.lower().strip()

    obsidian_note_keywords = [
        "crie uma nota no obsidian",
        "criar uma nota no obsidian",
        "cria uma nota no obsidian",
        "crie nota no obsidian",
        "criar nota no obsidian",
        "salve no obsidian",
        "salvar no obsidian",
        "anote no obsidian",
    ]

    if any(keyword in text for keyword in obsidian_note_keywords):
        return False

    keywords = [
        "crie um gitignore",
        "criar um gitignore",
        "cria um gitignore",
        "crie o gitignore",
        "criar o gitignore",
        "cria o gitignore",
        "crie .gitignore",
        "criar .gitignore",
        "cria .gitignore",
        "crie um .gitignore",
        "criar um .gitignore",
        "cria um .gitignore",
        "crie o .gitignore",
        "criar o .gitignore",
        "cria o .gitignore",
        "gere um gitignore",
        "gerar um gitignore",
        "gera um gitignore",
        "gere .gitignore",
        "gerar .gitignore",
        "gera .gitignore",
        "gere um .gitignore",
        "gerar um .gitignore",
        "gera um .gitignore",
    ]

    return any(keyword in text for keyword in keywords)


def extract_project_path_from_gitignore_message(message: str) -> str | None:
    text = message.strip()

    windows_match = re.search(r"[a-zA-Z]:\\[^<>|?*\n\r]+", text)

    if windows_match:
        return windows_match.group(0).strip().strip('"').strip("'")

    slash_match = re.search(r"[a-zA-Z]:/[^<>|?*\n\r]+", text)

    if slash_match:
        return slash_match.group(0).strip().strip('"').strip("'")

    lowered = text.lower()

    if "helix" in lowered:
        return "D:/Helix"

    return None


def should_overwrite_gitignore(message: str) -> bool:
    text = message.lower().strip()

    keywords = [
        "sobrescreva",
        "sobrescrever",
        "substitua",
        "substituir",
        "forçar",
        "force",
        "overwrite",
    ]

    return any(keyword in text for keyword in keywords)


def build_create_gitignore_response(user_message: str) -> str:
    project_path = extract_project_path_from_gitignore_message(user_message)

    if not project_path:
        return (
            "Consigo criar o `.gitignore`, mas preciso saber em qual projeto.\n\n"
            "Exemplo:\n"
            "`crie um gitignore no projeto D:\\Helix`"
        )

    overwrite = should_overwrite_gitignore(user_message)

    result = create_gitignore(
        project_path=project_path,
        overwrite=overwrite,
    )

    if result.get("created"):
        response = "`.gitignore` criado com sucesso.\n\n"
        response += f"Arquivo: `{result.get('path')}`\n"

        if result.get("overwritten"):
            response += "\nAtenção: o arquivo existente foi sobrescrito porque você pediu explicitamente."
        else:
            response += "\nNada foi apagado. Apenas criei o arquivo porque ele não existia."

        return response

    response = "Não criei o `.gitignore`.\n\n"
    response += f"Motivo: {result.get('reason')}\n"

    if result.get("path"):
        response += f"Caminho: `{result.get('path')}`\n"

    if result.get("requires_confirmation"):
        response += (
            "\nEle já existe. Por segurança, eu não sobrescrevi.\n"
            "Se quiser substituir mesmo assim, mande:\n"
            "`crie um gitignore no projeto "
            f"{project_path} e sobrescreva`"
        )

    return response