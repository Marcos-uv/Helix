from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from backend.modules.project_context.path_safety import (
    is_ignored_dir,
    is_sensitive_file,
    is_text_like_file,
    safe_resolve_path,
)
from backend.modules.project_context.project_config import MAX_RECENT_FILES
from backend.modules.project_context.project_resolver import resolve_project_reference


def list_recent_project_files(
    project_path: str | Path,
    limit: int = MAX_RECENT_FILES,
) -> list[dict[str, Any]]:
    root = safe_resolve_path(project_path)

    if not root.exists() or not root.is_dir():
        return []

    files: list[dict[str, Any]] = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        if is_ignored_dir(path.parent) or is_sensitive_file(path):
            continue

        if not is_text_like_file(path):
            continue

        try:
            stat = path.stat()
            files.append(
                {
                    "relative_path": str(path.relative_to(root)),
                    "size_kb": round(stat.st_size / 1024, 2),
                    "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                        timespec="seconds"
                    ),
                    "mtime": stat.st_mtime,
                }
            )

        except OSError:
            continue

    files.sort(key=lambda item: item["mtime"], reverse=True)

    for item in files:
        item.pop("mtime", None)

    return files[:limit]


def build_recent_project_files_response(
    message: str | None = None,
    path: str | None = None,
) -> str:
    project = resolve_project_reference(message=message, path=path)
    files = list_recent_project_files(project.path)

    if not files:
        return f"Não encontrei arquivos recentes legíveis em `{project.path}`."

    response = f"## Arquivos recentes em {project.name}\n\n"
    response += f"Projeto: `{project.path}`\n\n"

    for item in files:
        response += (
            f"- `{item.get('relative_path')}` — "
            f"{item.get('size_kb')} KB — {item.get('modified_at')}\n"
        )

    return response.strip()