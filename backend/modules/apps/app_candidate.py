from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AppCandidate:
    name: str

    launch_path: str

    target_path: str | None

    shortcut_path: str | None

    process_name: str | None

    source: str

    candidate_type: str

    app_type: str | None

    aliases: list[str]

    app_confidence: int
    launch_quality: int
    user_relevance: int
    risk_score: int
    final_score: int

    confidence: float

    is_launcher_candidate: bool
    is_blocked: bool
    requires_confirmation: bool

    reasons: list[str]
    penalties: list[str]
    blocked_reason: str | None = None