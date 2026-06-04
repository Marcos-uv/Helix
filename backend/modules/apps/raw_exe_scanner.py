from __future__ import annotations

import re
from pathlib import Path

from backend.modules.apps.app_candidate import AppCandidate
from backend.modules.apps.app_filters import (
    candidate_type_from_path,
    is_bad_path,
    is_suspicious_exe_name,
)
from backend.modules.apps.app_scan_config import (
    BAD_FOLDER_PARTS,
    FALLBACK_SCAN_ROOTS,
)
from backend.services.app_registry_service import normalize_app_name


def score_raw_exe(path: Path, root: Path) -> tuple[int, list[str], list[str]]:
    if not path.exists() or path.suffix.lower() != ".exe":
        return 0, ["não é executável"], []

    if is_bad_path(path):
        return 0, ["parece auxiliar, setup, updater, cache ou ferramenta interna"], []

    score = 30
    reasons = ["executável encontrado por fallback"]
    penalties: list[str] = []

    try:
        relative_parts = path.relative_to(root).parts
        depth = len(relative_parts) - 1
    except Exception:
        depth = 99

    if depth <= 2:
        score += 25
        reasons.append("profundidade baixa em pasta de programa")

    parent_name = normalize_app_name(path.parent.name).replace(" ", "")
    exe_name = normalize_app_name(path.stem).replace(" ", "")

    if parent_name and exe_name and (parent_name in exe_name or exe_name in parent_name):
        score += 25
        reasons.append("nome do exe combina com a pasta")

    path_text = str(path).lower()

    # Apps instalados por usuário, especialmente Spotify, ficam fora de Program Files.
    if "\\spotify\\" in path_text or "/spotify/" in path_text:
        score += 35
        reasons.append("caminho típico do Spotify")

    if "\\programs\\" in path_text or "/programs/" in path_text:
        score += 15
        reasons.append("pasta Programs do usuário")

    if "\\windowsapps\\" in path_text or "/windowsapps/" in path_text:
        score -= 10
        penalties.append("WindowsApps pode exigir abertura por atalho/URI")

    if is_suspicious_exe_name(path):
        score -= 20
        penalties.append("executável genérico/suspeito")

    return min(max(score, 0), 95), reasons, penalties


def iter_exes_limited(root: Path, max_depth: int, limit: int) -> list[Path]:
    results: list[Path] = []

    if not root.exists() or not root.is_dir():
        return results

    try:
        root = root.resolve()
    except Exception:
        return results

    stack = [(root, 0)]

    while stack and len(results) < limit:
        current, depth = stack.pop()

        if depth > max_depth:
            continue

        try:
            children = list(current.iterdir())
        except Exception:
            continue

        for child in children:
            if len(results) >= limit:
                break

            try:
                if child.is_dir():
                    if child.name.lower() not in BAD_FOLDER_PARTS:
                        stack.append((child, depth + 1))
                elif child.suffix.lower() == ".exe":
                    results.append(child)
            except Exception:
                continue

    return results


def collect_raw_exe_candidates(max_depth: int = 5, limit: int = 500) -> list[AppCandidate]:
    candidates: list[AppCandidate] = []
    per_root_limit = max(50, limit // max(len(FALLBACK_SCAN_ROOTS), 1))

    for root in FALLBACK_SCAN_ROOTS:
        if not root or not root.exists():
            continue

        for exe in iter_exes_limited(
            root,
            max_depth=max_depth,
            limit=per_root_limit,
        ):
            score, reasons, penalties = score_raw_exe(exe, root)

            if score < 70:
                continue

            name = exe.stem.replace("_", " ").replace("-", " ").strip()
            name = re.sub(r"\s+", " ", name).title()

            risk_score = 15
            if penalties:
                risk_score += 10

            candidates.append(
                AppCandidate(
                    name=name,
                    launch_path=str(exe),
                    target_path=str(exe),
                    shortcut_path=None,
                    process_name=exe.name,
                    source="raw_exe_fallback",
                    candidate_type=candidate_type_from_path(
                        str(exe),
                        fallback="app_principal",
                    ),
                    app_type=None,
                    aliases=[name, exe.stem, exe.name],
                    app_confidence=score,
                    launch_quality=score,
                    user_relevance=30,
                    risk_score=risk_score,
                    final_score=score,
                    confidence=round(score / 100, 2),
                    is_launcher_candidate=score >= 70,
                    is_blocked=False,
                    requires_confirmation=True,
                    reasons=reasons,
                    penalties=penalties,
                    blocked_reason=None,
                )
            )

    return candidates