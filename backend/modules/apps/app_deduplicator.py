from __future__ import annotations

from pathlib import Path

from backend.modules.apps.app_candidate import AppCandidate
from backend.services.app_registry_service import normalize_app_name


def candidate_key(candidate: AppCandidate) -> str:
    return str(Path(candidate.launch_path)).lower()


def deduplicate_candidates(candidates: list[AppCandidate]) -> list[AppCandidate]:
    priority = {
        "start_menu": 4,
        "desktop": 3,
        "windows_uninstall_registry": 2,
        "raw_exe_fallback": 1,
    }

    best_by_key: dict[str, AppCandidate] = {}
    best_by_name: dict[str, AppCandidate] = {}

    for candidate in candidates:
        key = candidate_key(candidate)
        name_key = normalize_app_name(candidate.name)

        current = best_by_key.get(key)

        if current is None or (
            priority.get(candidate.source, 0),
            candidate.final_score,
        ) > (
            priority.get(current.source, 0),
            current.final_score,
        ):
            best_by_key[key] = candidate

        current_name = best_by_name.get(name_key)

        if current_name is None or (
            priority.get(candidate.source, 0),
            candidate.final_score,
        ) > (
            priority.get(current_name.source, 0),
            current_name.final_score,
        ):
            best_by_name[name_key] = candidate

    merged = list(best_by_key.values())

    # Remove duplicação visual simples:
    # mesmo nome vindo de registry e exe bruto, por exemplo.
    final: dict[str, AppCandidate] = {}

    for candidate in merged:
        name_key = normalize_app_name(candidate.name)
        preferred = best_by_name.get(name_key, candidate)
        final[candidate_key(preferred)] = preferred

    return sorted(
        final.values(),
        key=lambda item: (
            item.source != "start_menu",
            item.source != "desktop",
            item.name.lower(),
        ),
    )