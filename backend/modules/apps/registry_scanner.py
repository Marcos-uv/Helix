from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from backend.modules.apps.app_candidate import AppCandidate
from backend.modules.apps.app_filters import (
    clean_display_name,
    contains_bad_keyword,
    candidate_type_from_path,
    is_bad_path,
    is_suspicious_exe_name,
)
from backend.modules.apps.app_powershell import run_powershell_json
from backend.services.app_registry_service import normalize_app_name


def read_uninstall_registry() -> list[dict[str, Any]]:
    script = r"""
$roots = @(
    'HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
    'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*'
)
$items = @()
foreach ($root in $roots) {
    Get-ItemProperty $root -ErrorAction SilentlyContinue | ForEach-Object {
        if ($_.DisplayName) {
            $items += [PSCustomObject]@{
                DisplayName = $_.DisplayName
                DisplayIcon = $_.DisplayIcon
                InstallLocation = $_.InstallLocation
                Publisher = $_.Publisher
            }
        }
    }
}
$items | ConvertTo-Json -Depth 4
"""
    return run_powershell_json(script)


def extract_icon_exe(display_icon: str | None) -> str | None:
    if not display_icon:
        return None

    value = os.path.expandvars(str(display_icon)).strip().strip('"')

    # DisplayIcon costuma vir como:
    # "C:\\Path\\App.exe",0
    match = re.search(r"(.+?\.exe)", value, flags=re.IGNORECASE)
    if not match:
        return None

    raw_path = match.group(1).strip().strip('"')
    candidate = Path(raw_path)

    try:
        if not candidate.exists():
            return None

        if is_bad_path(candidate):
            return None

        if contains_bad_keyword(candidate.name):
            return None

        return str(candidate)

    except (PermissionError, OSError):
        return None


def find_main_exe_in_install_location(
    location: str | None,
    display_name: str,
) -> str | None:
    if not location:
        return None

    root = Path(os.path.expandvars(str(location)).strip().strip('"'))

    if not root.exists() or not root.is_dir():
        return None

    normalized_display = normalize_app_name(display_name).replace(" ", "")
    candidates = []

    try:
        for exe in root.rglob("*.exe"):
            if is_bad_path(exe):
                continue

            normalized_exe = normalize_app_name(exe.stem).replace(" ", "")
            score = 0

            if normalized_exe and normalized_exe in normalized_display:
                score += 40

            if normalized_display and normalized_display in normalized_exe:
                score += 40

            if exe.parent == root:
                score += 20

            if is_suspicious_exe_name(exe):
                score -= 25

            candidates.append((score, exe))

            if len(candidates) >= 80:
                break

    except Exception:
        return None

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)

    best_score, best_path = candidates[0]

    if best_score < 20:
        return None

    return str(best_path)


def collect_registry_candidates() -> list[AppCandidate]:
    candidates: list[AppCandidate] = []

    for item in read_uninstall_registry():
        name = clean_display_name(str(item.get("DisplayName") or ""))

        if not name or contains_bad_keyword(name):
            continue

        exe_path = extract_icon_exe(item.get("DisplayIcon"))

        if not exe_path:
            exe_path = find_main_exe_in_install_location(
                item.get("InstallLocation"),
                name,
            )

        if not exe_path:
            continue

        path = Path(exe_path)

        if is_bad_path(path) or contains_bad_keyword(path.name):
            continue

        process_name = path.name if path.suffix.lower() == ".exe" else None

        penalties = ["fonte menos confiável que Menu Iniciar"]
        app_confidence = 78
        launch_quality = 75
        user_relevance = 40
        risk_score = 20
        final_score = 76
        requires_confirmation = True

        if is_suspicious_exe_name(path):
            penalties.append("executável genérico/suspeito vindo do registro")
            launch_quality -= 10
            risk_score += 15
            final_score -= 15

        final_score = max(final_score, 0)
        confidence = round(final_score / 100, 2)

        candidates.append(
            AppCandidate(
                name=name,
                launch_path=str(path),
                target_path=str(path),
                shortcut_path=None,
                process_name=process_name,
                source="windows_uninstall_registry",
                candidate_type=candidate_type_from_path(
                    str(path),
                    fallback="app_principal",
                ),
                app_type=None,
                aliases=[
                    alias
                    for alias in [name, path.stem, process_name or ""]
                    if alias
                ],
                app_confidence=app_confidence,
                launch_quality=launch_quality,
                user_relevance=user_relevance,
                risk_score=risk_score,
                final_score=final_score,
                confidence=confidence,
                is_launcher_candidate=final_score >= 60,
                is_blocked=False,
                requires_confirmation=requires_confirmation,
                reasons=["registro de programas instalados do Windows"],
                penalties=penalties,
                blocked_reason=None,
            )
        )

    return candidates