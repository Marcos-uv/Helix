from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.modules.project_context.project_config import (
    IGNORED_DIRS,
    IMPORTANT_FILE_NAMES,
    MAX_STRUCTURE_ITEMS,
)

IGNORED_DIRS_LOCAL = {item.lower() for item in IGNORED_DIRS}

from backend.modules.project_context.path_safety import (
    is_ignored_dir,
    is_sensitive_file,
    is_text_like_file,
    safe_resolve_path,
)
from backend.modules.project_context.project_resolver import resolve_project_reference



def detect_project_technologies(root: Path) -> list[str]:
    technologies: set[str] = set()

    checks = {
        "Python": ["requirements.txt", "pyproject.toml", "Pipfile", "setup.py"],
        "FastAPI": ["main.py"],
        "Django": ["manage.py"],
        "Node.js": ["package.json"],
        "React/Vite": ["vite.config.js", "vite.config.ts"],
        "Next.js": ["next.config.js", "next.config.ts"],
        "Docker": ["Dockerfile", "docker-compose.yml", "docker-compose.yaml"],
        "PostgreSQL/SQL": [],
    }

    for tech, files in checks.items():
        for file_name in files:
            if (root / file_name).exists():
                technologies.add(tech)

    if (root / "backend").exists():
        technologies.add("Backend")

    if (root / "frontend").exists():
        technologies.add("Frontend")

    if any(root.rglob("*.sql")):
        technologies.add("PostgreSQL/SQL")

    return sorted(technologies)


def find_important_files(root: Path, limit: int = 80) -> list[dict[str, Any]]:
    important: list[dict[str, Any]] = []

    if not root.exists() or not root.is_dir():
        return important

    for path in root.rglob("*"):
        if len(important) >= limit:
            break

        if not path.is_file():
            continue

        if is_ignored_dir(path.parent):
            continue

        if is_sensitive_file(path):
            continue

        if (
            path.name in IMPORTANT_FILE_NAMES
            or path.suffix.lower() in {".py", ".js", ".ts", ".html", ".css", ".md"}
        ):
            try:
                stat = path.stat()
                important.append(
                    {
                        "name": path.name,
                        "relative_path": str(path.relative_to(root)),
                        "size_kb": round(stat.st_size / 1024, 2),
                        "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                            timespec="seconds"
                        ),
                    }
                )
            except OSError:
                continue

    return important


def scan_project_structure(
    project_path: str | Path,
    max_depth: int = 4,
    max_items: int = MAX_STRUCTURE_ITEMS,
) -> dict[str, Any]:
    root = safe_resolve_path(project_path)

    if not root.exists():
        return {
            "status": "error",
            "reason": "path_not_found",
            "path": str(root),
            "message": "O caminho do projeto não existe.",
        }

    if not root.is_dir():
        return {
            "status": "error",
            "reason": "not_a_directory",
            "path": str(root),
            "message": "O caminho informado não é uma pasta.",
        }

    items: list[dict[str, Any]] = []
    ignored_count = 0
    file_count = 0
    dir_count = 0

    base_depth = len(root.parts)

    for current, dirs, files in os.walk(root):
        current_path = Path(current)
        depth = len(current_path.parts) - base_depth

        dirs[:] = [d for d in dirs if d.lower() not in IGNORED_DIRS_LOCAL]

        if depth > max_depth:
            dirs[:] = []
            continue

        if is_ignored_dir(current_path):
            ignored_count += 1
            dirs[:] = []
            continue

        if len(items) >= max_items:
            break

        if current_path != root:
            try:
                items.append(
                    {
                        "type": "dir",
                        "relative_path": str(current_path.relative_to(root)),
                        "depth": depth,
                    }
                )
                dir_count += 1
            except ValueError:
                pass

        for file_name in files:
            if len(items) >= max_items:
                break

            file_path = current_path / file_name

            if is_sensitive_file(file_path):
                ignored_count += 1
                continue

            try:
                stat = file_path.stat()
                items.append(
                    {
                        "type": "file",
                        "relative_path": str(file_path.relative_to(root)),
                        "depth": depth + 1,
                        "size_kb": round(stat.st_size / 1024, 2),
                        "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                            timespec="seconds"
                        ),
                        "is_text": is_text_like_file(file_path),
                        "is_important": file_path.name in IMPORTANT_FILE_NAMES,
                    }
                )
                file_count += 1
            except OSError:
                ignored_count += 1

    technologies = detect_project_technologies(root)
    important_files = find_important_files(root)

    return {
        "status": "ok",
        "path": str(root),
        "name": root.name,
        "technologies": technologies,
        "items": items,
        "counts": {
            "items_returned": len(items),
            "files_seen": file_count,
            "dirs_seen": dir_count,
            "ignored": ignored_count,
        },
        "important_files": important_files[:30],
        "truncated": len(items) >= max_items,
    }


def build_tree_text(items: list[dict[str, Any]], max_lines: int = 120) -> str:
    lines: list[str] = []

    for item in items[:max_lines]:
        depth = int(item.get("depth", 0))
        indent = "  " * max(depth - 1, 0)
        icon = "📁" if item.get("type") == "dir" else "📄"
        rel = item.get("relative_path", "")
        lines.append(f"{indent}{icon} {rel}")

    if len(items) > max_lines:
        lines.append(f"... e mais {len(items) - max_lines} item(ns).")

    return "\n".join(lines)


def build_project_structure_response(
    message: str | None = None,
    path: str | None = None,
) -> str:
    project = resolve_project_reference(message=message, path=path)
    scan = scan_project_structure(project.path)

    if scan.get("status") != "ok":
        return (
            "Não consegui analisar esse projeto.\n\n"
            f"- Caminho: `{scan.get('path')}`\n"
            f"- Motivo: {scan.get('message') or scan.get('reason')}"
        )

    technologies = ", ".join(scan.get("technologies", [])) or "não detectadas"
    counts = scan.get("counts", {})
    important_files = scan.get("important_files", [])

    response = "## Visão do projeto\n\n"
    response += f"- Projeto: **{project.name}**\n"
    response += f"- Caminho: `{project.path}`\n"

    if project.is_self:
        response += "- Identidade: esta pasta é o próprio projeto/corpo da Helix.\n"

    response += f"- Fonte da resolução: `{project.source}`\n"
    response += f"- Tecnologias detectadas: {technologies}\n"
    response += f"- Arquivos listados: `{counts.get('files_seen', 0)}`\n"
    response += f"- Pastas listadas: `{counts.get('dirs_seen', 0)}`\n"
    response += f"- Ignorados por segurança/performance: `{counts.get('ignored', 0)}`\n"

    if scan.get("truncated"):
        response += "- Observação: a listagem foi truncada para evitar resposta gigante.\n"

    if important_files:
        response += "\n## Arquivos importantes detectados\n\n"
        for item in important_files[:20]:
            response += f"- `{item.get('relative_path')}` — {item.get('size_kb')} KB\n"

    response += "\n## Estrutura resumida\n\n"
    response += "```text\n"
    response += build_tree_text(scan.get("items", []), max_lines=90)
    response += "\n```"

    return response.strip()