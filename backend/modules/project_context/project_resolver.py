from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.modules.project_context.project_config import (
    HELIX_PROJECT_ROOT,
    KNOWN_PROJECTS,
    ProjectResolution,
)
from backend.modules.project_context.path_safety import (
    extract_windows_path,
    normalize_text,
    safe_resolve_path,
)


def get_known_projects() -> list[dict[str, Any]]:
    projects = []

    for key, data in KNOWN_PROJECTS.items():
        path = Path(data["path"])
        projects.append(
            {
                "key": key,
                "name": data.get("name", key),
                "path": str(path),
                "description": data.get("description", ""),
                "is_self": bool(data.get("is_self", False)),
                "exists": path.exists(),
                "aliases": data.get("aliases", []),
            }
        )

    return projects


def resolve_project_reference(
    message: str | None = None,
    path: str | None = None,
) -> ProjectResolution:
    """
    Resolve qual projeto deve ser analisado.

    Prioridade:
    1. Caminho explícito informado.
    2. Caminho dentro da mensagem.
    3. Referências a Helix/seu projeto/sua pasta.
    4. Fallback: Helix.
    """
    if path:
        resolved = safe_resolve_path(path)
        return ProjectResolution(
            name=resolved.name or str(resolved),
            path=resolved,
            description="Projeto/pasta informado explicitamente pelo usuário.",
            is_self=resolved == HELIX_PROJECT_ROOT,
            source="explicit_path",
        )

    message = message or ""
    explicit_path = extract_windows_path(message)

    if explicit_path:
        resolved = safe_resolve_path(explicit_path)
        return ProjectResolution(
            name=resolved.name or str(resolved),
            path=resolved,
            description="Projeto/pasta detectado na mensagem do usuário.",
            is_self=resolved == HELIX_PROJECT_ROOT,
            source="message_path",
        )

    text = normalize_text(message)

    for key, data in KNOWN_PROJECTS.items():
        aliases = [normalize_text(alias) for alias in data.get("aliases", [])]

        if key in text or any(alias in text for alias in aliases):
            resolved = safe_resolve_path(data["path"])
            return ProjectResolution(
                name=data.get("name", key),
                path=resolved,
                description=data.get("description", ""),
                is_self=bool(data.get("is_self", False)),
                source="known_project",
            )

    data = KNOWN_PROJECTS["helix"]
    return ProjectResolution(
        name=data["name"],
        path=safe_resolve_path(data["path"]),
        description=data["description"],
        is_self=True,
        source="fallback_helix",
    )