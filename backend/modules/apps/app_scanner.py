from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from backend.modules.apps.app_candidate import AppCandidate
from backend.modules.apps.app_deduplicator import deduplicate_candidates
from backend.modules.apps.raw_exe_scanner import collect_raw_exe_candidates
from backend.modules.apps.registry_scanner import collect_registry_candidates
from backend.modules.apps.shortcut_scanner import (
    collect_desktop_candidates,
    collect_start_menu_candidates,
)
from backend.services.app_registry_service import (
    guess_app_type,
    refresh_known_apps_cache,
    upsert_known_app,
)


def candidate_to_saved_item(candidate: AppCandidate, app) -> dict[str, Any]:
    return {
        "id": app.id,
        "name": candidate.name,

        # Compatibilidade com o app_registry atual.
        "exe_path": candidate.launch_path,

        # Novo modelo rico do scanner.
        "launch_path": candidate.launch_path,
        "target_path": candidate.target_path,
        "shortcut_path": candidate.shortcut_path,

        "process_name": candidate.process_name,
        "source": candidate.source,
        "candidate_type": candidate.candidate_type,
        "app_type": candidate.app_type,

        "app_confidence": candidate.app_confidence,
        "launch_quality": candidate.launch_quality,
        "user_relevance": candidate.user_relevance,
        "risk_score": candidate.risk_score,
        "final_score": candidate.final_score,

        # Compatibilidade visual antiga.
        "score": candidate.final_score,

        "confidence": candidate.confidence,
        "is_launcher_candidate": candidate.is_launcher_candidate,
        "is_blocked": candidate.is_blocked,
        "requires_confirmation": candidate.requires_confirmation,
        "is_active": app.is_active,

        "aliases": candidate.aliases,
        "reasons": candidate.reasons,
        "penalties": candidate.penalties,
        "blocked_reason": candidate.blocked_reason,
    }


def collect_all_app_candidates(max_depth: int = 5, limit: int = 500) -> tuple[list[AppCandidate], list[dict[str, str]]]:
    errors: list[dict[str, str]] = []
    candidates: list[AppCandidate] = []

    try:
        candidates.extend(collect_start_menu_candidates())
    except Exception as exc:
        errors.append({"source": "start_menu", "error": str(exc)})

    try:
        candidates.extend(collect_desktop_candidates())
    except Exception as exc:
        errors.append({"source": "desktop", "error": str(exc)})

    try:
        candidates.extend(collect_registry_candidates())
    except Exception as exc:
        errors.append({"source": "windows_uninstall_registry", "error": str(exc)})

    try:
        remaining_limit = max(limit - len(candidates), 100)
        candidates.extend(
            collect_raw_exe_candidates(
                max_depth=max_depth,
                limit=remaining_limit,
            )
        )
    except Exception as exc:
        errors.append({"source": "raw_exe_fallback", "error": str(exc)})

    candidates = deduplicate_candidates(candidates)[:limit]

    return candidates, errors


def scan_apps(db: Session, max_depth: int = 5, limit: int = 500) -> dict[str, Any]:
    candidates, errors = collect_all_app_candidates(
        max_depth=max_depth,
        limit=limit,
    )

    saved_apps = []
    ignored_apps = []

    for candidate in candidates:
        try:
            app = upsert_known_app(
                db,
                name=candidate.name,
                exe_path=candidate.launch_path,
                process_name=candidate.process_name,
                aliases=candidate.aliases,
                app_type=candidate.app_type or guess_app_type(
                    candidate.name,
                    candidate.launch_path,
                ),
                source=candidate.source,
                confidence=candidate.confidence,
            )

            item = candidate_to_saved_item(candidate, app)

            if app.is_active:
                saved_apps.append(item)
            else:
                ignored_apps.append(
                    {
                        **item,
                        "ignored_reason": "bloqueado pelo filtro do registro",
                    }
                )

        except Exception as exc:
            db.rollback()
            errors.append(
                {
                    "source": candidate.source,
                    "name": candidate.name,
                    "error": str(exc),
                }
            )

    try:
        cache_result = refresh_known_apps_cache(db)
    except Exception as exc:
        cache_result = {"status": "error", "error": str(exc)}
        errors.append({"source": "cache", "error": str(exc)})

    return {
        "status": "ok",
        "scanned_files": len(candidates),
        "saved_apps": len(saved_apps),
        "ignored_apps": len(ignored_apps),
        "errors": errors,
        "cache": cache_result,
        "sources": {
            "start_menu": len(
                [item for item in candidates if item.source == "start_menu"]
            ),
            "desktop": len(
                [item for item in candidates if item.source == "desktop"]
            ),
            "windows_uninstall_registry": len(
                [
                    item
                    for item in candidates
                    if item.source == "windows_uninstall_registry"
                ]
            ),
            "raw_exe_fallback": len(
                [
                    item
                    for item in candidates
                    if item.source == "raw_exe_fallback"
                ]
            ),
        },
        "saved_preview": saved_apps[:30],
        "ignored_preview": ignored_apps[:20],
    }