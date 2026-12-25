from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.modules.project_context.code_summary import summarize_code_content
from backend.modules.project_context.path_safety import (
    is_ignored_dir,
    is_sensitive_file,
    is_text_like_file,
    normalize_text,
    safe_resolve_path,
)
from backend.modules.project_context.project_config import MAX_FILE_READ_CHARS
from backend.modules.project_context.project_resolver import resolve_project_reference


def find_file_in_project(
    project_path: str | Path,
    file_query: str,
    limit: int = 20,
) -> list[dict[str, Any]]:
    root = safe_resolve_path(project_path)
    query = normalize_text(file_query)

    if not root.exists() or not root.is_dir():
        return []

    matches: list[dict[str, Any]] = []

    for path in root.rglob("*"):
        if len(matches) >= limit:
            break

        if not path.is_file():
            continue

        if is_ignored_dir(path.parent) or is_sensitive_file(path):
            continue

        rel = str(path.relative_to(root))
        name = path.name

        normalized_name = normalize_text(name)
        normalized_rel = normalize_text(rel)

        if query == normalized_name or query in normalized_name or query in normalized_rel:
            try:
                stat = path.stat()
                matches.append(
                    {
                        "name": name,
                        "relative_path": rel,
                        "size_kb": round(stat.st_size / 1024, 2),
                        "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                            timespec="seconds"
                        ),
                        "is_text": is_text_like_file(path),
                    }
                )
            except OSError:
                continue

    return matches


def read_project_file(
    project_path: str | Path,
    relative_path: str,
    max_chars: int = MAX_FILE_READ_CHARS,
) -> dict[str, Any]:
    root = safe_resolve_path(project_path)
    target = safe_resolve_path(root / relative_path)

    try:
        target.relative_to(root)
    except ValueError:
        return {
            "status": "error",
            "reason": "outside_project",
            "message": "O arquivo solicitado está fora da pasta do projeto.",
        }

    if not target.exists():
        return {
            "status": "error",
            "reason": "file_not_found",
            "message": "Arquivo não encontrado.",
            "path": str(target),
        }

    if not target.is_file():
        return {
            "status": "error",
            "reason": "not_a_file",
            "message": "O caminho encontrado não é um arquivo.",
            "path": str(target),
        }

    if is_sensitive_file(target):
        return {
            "status": "error",
            "reason": "sensitive_file",
            "message": "Arquivo sensível bloqueado por segurança.",
            "path": str(target),
        }

    if not is_text_like_file(target):
        return {
            "status": "error",
            "reason": "unsupported_file_type",
            "message": "Não vou ler esse tipo de arquivo como texto por padrão.",
            "path": str(target),
        }

    try:
        content = target.read_text(encoding="utf-8", errors="replace")
        truncated = len(content) > max_chars
        content = content[:max_chars]
        stat = target.stat()

        return {
            "status": "ok",
            "path": str(target),
            "relative_path": str(target.relative_to(root)),
            "size_kb": round(stat.st_size / 1024, 2),
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                timespec="seconds"
            ),
            "content": content,
            "truncated": truncated,
        }

    except OSError as exc:
        return {
            "status": "error",
            "reason": "read_error",
            "message": str(exc),
            "path": str(target),
        }


def extract_file_reference(message: str) -> str | None:
    text = message.strip()
    lowered = normalize_text(text)

    if "main.py" in lowered or re.search(r"\bmain\b", lowered):
        return "main.py"

    patterns = [
        r"arquivo\s+([\w\-.\\/]+)",
        r"dentro do\s+([\w\-.\\/]+)",
        r"no\s+([\w\-.\\/]+\.\w+)",
        r"ler\s+([\w\-.\\/]+\.\w+)",
        r"leia\s+([\w\-.\\/]+\.\w+)",
        r"abre\s+([\w\-.\\/]+\.\w+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            return match.group(1).strip()

    return None


def build_project_file_response(message: str, path: str | None = None) -> str:
    project = resolve_project_reference(message=message, path=path)
    file_ref = extract_file_reference(message)

    if not file_ref:
        return (
            "Entendi que você quer olhar um arquivo do projeto, mas não identifiquei qual.\n\n"
            "Exemplos:\n"
            "- `o que tem no main.py?`\n"
            "- `leia backend/main.py`\n"
            "- `mostra o arquivo backend/modules/chat/chat_orchestrator.py`"
        )

    matches = find_file_in_project(project.path, file_ref)

    if not matches:
        return (
            f"Não encontrei `{file_ref}` dentro de `{project.path}`.\n\n"
            "Talvez o arquivo esteja em outro caminho ou com outro nome."
        )

    chosen = matches[0]

    if file_ref.lower() == "main.py":
        for item in matches:
            rel = item.get("relative_path", "").replace("\\", "/").lower()

            if rel.endswith("backend/main.py"):
                chosen = item
                break

    if len(matches) > 1 and file_ref.lower() != "main.py":
        options = "\n".join(
            f"- `{item.get('relative_path')}`"
            for item in matches[:10]
        )

        return (
            f"Encontrei mais de um arquivo parecido com `{file_ref}` em **{project.name}**.\n\n"
            f"{options}\n\n"
            "Me diga o caminho exato para eu ler sem chutar."
        )

    read = read_project_file(project.path, chosen["relative_path"])

    if read.get("status") != "ok":
        return (
            "Não consegui ler o arquivo.\n\n"
            f"- Arquivo: `{chosen.get('relative_path')}`\n"
            f"- Motivo: {read.get('message') or read.get('reason')}"
        )

    content = read.get("content", "")
    truncated_note = (
        "\n\n> Observação: conteúdo truncado por segurança/tamanho."
        if read.get("truncated")
        else ""
    )

    summary = summarize_code_content(chosen["relative_path"], content)

    response = f"## Arquivo lido: `{read.get('relative_path')}`\n\n"
    response += f"- Projeto: **{project.name}**\n"
    response += f"- Caminho: `{read.get('path')}`\n"
    response += f"- Tamanho: `{read.get('size_kb')} KB`\n"
    response += f"- Modificado em: `{read.get('modified_at')}`\n"

    response += "\n## Leitura rápida\n\n"
    response += summary

    response += "\n\n## Trecho inicial\n\n"
    response += "```text\n"
    response += content[:5000]
    response += "\n```"
    response += truncated_note

    return response.strip()


def resolve_requested_project_file(
    message: str,
    path: str | None = None,
) -> dict[str, Any]:
    project = resolve_project_reference(message=message, path=path)
    file_ref = extract_file_reference(message)

    if not file_ref:
        return {
            "status": "error",
            "reason": "file_ref_not_found",
            "message": "Não identifiquei qual arquivo do projeto você quer analisar.",
            "project": project,
        }

    matches = find_file_in_project(project.path, file_ref)

    if not matches:
        return {
            "status": "error",
            "reason": "file_not_found",
            "message": f"Não encontrei `{file_ref}` dentro de `{project.path}`.",
            "project": project,
            "file_ref": file_ref,
        }

    chosen = matches[0]

    if file_ref.lower() == "main.py":
        for item in matches:
            rel = item.get("relative_path", "").replace("\\", "/").lower()

            if rel.endswith("backend/main.py"):
                chosen = item
                break

    if len(matches) > 1 and file_ref.lower() != "main.py":
        return {
            "status": "multiple_matches",
            "project": project,
            "file_ref": file_ref,
            "matches": matches[:10],
        }

    read = read_project_file(project.path, chosen["relative_path"])

    if read.get("status") != "ok":
        return {
            "status": "error",
            "reason": read.get("reason"),
            "message": read.get("message"),
            "project": project,
            "file_ref": file_ref,
            "chosen": chosen,
            "read": read,
        }

    return {
        "status": "ok",
        "project": project,
        "file_ref": file_ref,
        "chosen": chosen,
        "read": read,
    }