from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from backend.services.app_registry_service import normalize_app_name

from backend.modules.apps.app_candidate import AppCandidate
from backend.modules.apps.app_filters import (
    clean_display_name,
    contains_bad_keyword,
    candidate_type_from_path,
    is_suspicious_exe_name,
)
from backend.modules.apps.app_powershell import run_powershell_json
from backend.modules.apps.app_scan_config import (
    BAD_START_MENU_EXACT_NAMES,
    BAD_START_MENU_FOLDER_PARTS,
    COMMON_DESKTOP_ROOTS,
    COMMON_START_MENU_ROOTS,
)


def resolve_shortcuts(roots: list[Path]) -> list[dict[str, Any]]:
    roots_clean = [str(root) for root in roots if root and str(root)]
    roots_json = json.dumps(roots_clean)

    script = rf"""
$roots = ConvertFrom-Json '{roots_json}'
$shell = New-Object -ComObject WScript.Shell
$items = @()
foreach ($root in $roots) {{
    if (Test-Path $root) {{
        Get-ChildItem -Path $root -Filter *.lnk -Recurse -ErrorAction SilentlyContinue | ForEach-Object {{
            try {{
                $shortcut = $shell.CreateShortcut($_.FullName)
                $items += [PSCustomObject]@{{
                    Name = $_.BaseName
                    ShortcutPath = $_.FullName
                    TargetPath = $shortcut.TargetPath
                    Arguments = $shortcut.Arguments
                    WorkingDirectory = $shortcut.WorkingDirectory
                }}
            }} catch {{}}
        }}
    }}
}}
$items | ConvertTo-Json -Depth 4
"""

    return run_powershell_json(script)


def resolve_start_menu_shortcuts() -> list[dict[str, Any]]:
    return resolve_shortcuts(COMMON_START_MENU_ROOTS)


def resolve_desktop_shortcuts() -> list[dict[str, Any]]:
    return resolve_shortcuts(COMMON_DESKTOP_ROOTS)


def parse_process_from_shortcut(
    target_path: str | None,
    arguments: str | None,
) -> str | None:
    args = arguments or ""

    # Discord e alguns launchers usam Update.exe --processStart App.exe.
    match = re.search(
        r"--processStart\s+['\"]?([^'\"\s]+\.exe)",
        args,
        flags=re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()

    if target_path:
        target = Path(target_path)
        if target.suffix.lower() == ".exe" and not contains_bad_keyword(target.name):
            return target.name

    return None


def aliases_for_shortcut(
    name: str,
    target_path: str | None,
    process_name: str | None,
) -> list[str]:
    aliases = {name, normalize_app_name(name)}

    if process_name:
        aliases.add(process_name)
        aliases.add(Path(process_name).stem)

    if target_path:
        target = Path(target_path)
        aliases.add(target.stem)

    # Atalhos costumam vir com sufixos chatos.
    cleaned = re.sub(
        r"\b(shortcut|atalho)\b",
        "",
        name,
        flags=re.IGNORECASE,
    ).strip()

    if cleaned:
        aliases.add(cleaned)

    return sorted({alias for alias in aliases if alias})


def is_bad_shortcut(shortcut_path: str, name: str) -> bool:
    normalized_name = normalize_app_name(name)

    if normalized_name in BAD_START_MENU_EXACT_NAMES:
        return True

    path_text = str(shortcut_path).lower().replace("\\", "/")

    if any(f"/{folder}/" in path_text for folder in BAD_START_MENU_FOLDER_PARTS):
        return True

    return False


def score_shortcut(
    item: dict[str, Any],
    source: str,
) -> tuple[int, list[str], list[str]]:
    name = clean_display_name(str(item.get("Name") or ""))
    shortcut_path = str(item.get("ShortcutPath") or "")
    target_path = str(item.get("TargetPath") or "")

    if source == "desktop":
        score = 92
        reasons = ["atalho da Área de Trabalho"]
    else:
        score = 95
        reasons = ["atalho do Menu Iniciar"]

    penalties: list[str] = []

    if not name or not shortcut_path:
        return 0, ["atalho sem nome ou caminho"], []

    if is_bad_shortcut(shortcut_path, name):
        return 0, ["atalho administrativo/do Windows ignorado"], []

    if contains_bad_keyword(name):
        return 0, ["atalho parece instalador, updater, helper ou utilitário"], []

    if target_path:
        target = Path(target_path)

        if contains_bad_keyword(target.name):
            # Não bloqueia automaticamente se o nome do atalho for humano,
            # porque launchers como Discord podem usar Update.exe por baixo.
            score -= 15
            penalties.append("destino parece launcher auxiliar, mas atalho é humano")

        if is_suspicious_exe_name(target):
            score -= 10
            penalties.append("executável de destino tem nome genérico/suspeito")

    return max(score, 0), reasons, penalties


def collect_shortcut_candidates(
    items: list[dict[str, Any]],
    source: str,
) -> list[AppCandidate]:
    candidates: list[AppCandidate] = []

    for item in items:
        name = clean_display_name(str(item.get("Name") or ""))
        shortcut_path = str(item.get("ShortcutPath") or "")
        target_path = str(item.get("TargetPath") or "")
        arguments = str(item.get("Arguments") or "")

        score, reasons, penalties = score_shortcut(item, source=source)

        if score < 70:
            continue

        shortcut = Path(shortcut_path)

        if not shortcut.exists():
            continue

        process_name = parse_process_from_shortcut(target_path, arguments)
        candidate_type = candidate_type_from_path(target_path, fallback="shortcut")

        risk_score = 5
        if penalties:
            risk_score += 10

        candidates.append(
            AppCandidate(
                name=name,
                launch_path=str(shortcut),
                target_path=target_path or None,
                shortcut_path=shortcut_path or str(shortcut),
                process_name=process_name,
                source=source,
                candidate_type=candidate_type,
                app_type=None,
                aliases=aliases_for_shortcut(name, target_path, process_name),
                app_confidence=score,
                launch_quality=95 if source == "start_menu" else 92,
                user_relevance=55 if source == "desktop" else 50,
                risk_score=risk_score,
                final_score=score,
                confidence=round(score / 100, 2),
                is_launcher_candidate=True,
                is_blocked=False,
                requires_confirmation=score < 85,
                reasons=reasons,
                penalties=penalties,
                blocked_reason=None,
            )
        )

    return candidates


def collect_start_menu_candidates() -> list[AppCandidate]:
    return collect_shortcut_candidates(
        items=resolve_start_menu_shortcuts(),
        source="start_menu",
    )


def collect_desktop_candidates() -> list[AppCandidate]:
    return collect_shortcut_candidates(
        items=resolve_desktop_shortcuts(),
        source="desktop",
    )