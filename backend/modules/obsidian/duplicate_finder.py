from difflib import SequenceMatcher
import re

from backend.modules.obsidian.obsidian_config import (
    HELIX_BRAIN_DIR,
    OBSIDIAN_VAULT_PATH,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.file_utils import read_text_file


def normalize_note_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"---.*?---", "", text, flags=re.DOTALL)
    text = re.sub(r"\[\[|\]\]", "", text)
    text = re.sub(r"#+", "", text)
    text = re.sub(r"[*_`>-]", " ", text)
    text = re.sub(r"[^a-z0-9áàâãéèêíóôõúç\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def calculate_text_similarity(a: str, b: str) -> float:
    normalized_a = normalize_note_text(a)
    normalized_b = normalize_note_text(b)

    if not normalized_a or not normalized_b:
        return 0.0

    sequence_score = SequenceMatcher(
        None,
        normalized_a,
        normalized_b,
    ).ratio()

    words_a = set(normalized_a.split())
    words_b = set(normalized_b.split())

    intersection = len(words_a & words_b)
    union = len(words_a | words_b)

    word_score = intersection / union if union else 0.0

    return max(sequence_score, word_score)


def calculate_title_similarity(a: str, b: str) -> float:
    normalized_a = normalize_note_text(a)
    normalized_b = normalize_note_text(b)

    if not normalized_a or not normalized_b:
        return 0.0

    return SequenceMatcher(None, normalized_a, normalized_b).ratio()


def find_possible_duplicate_notes(
    relative_path: str,
    threshold: float = 0.72,
    limit: int = 5,
) -> dict:
    ensure_obsidian_structure()

    source_path = OBSIDIAN_VAULT_PATH / relative_path

    if not source_path.exists():
        return {
            "found": False,
            "error": "Nota de origem não encontrada.",
            "source": relative_path,
        }

    if source_path.suffix.lower() != ".md":
        return {
            "found": False,
            "error": "O arquivo de origem não é Markdown.",
            "source": relative_path,
        }

    try:
        source_path.relative_to(OBSIDIAN_VAULT_PATH)
    except ValueError:
        return {
            "found": False,
            "error": "Caminho fora do vault bloqueado por segurança.",
            "source": relative_path,
        }

    source_content = read_text_file(source_path, max_chars=10000)
    source_title = source_path.stem

    candidates = []
    matches = []

    for candidate_path in HELIX_BRAIN_DIR.rglob("*.md"):
        if candidate_path == source_path:
            continue

        candidate_content = read_text_file(candidate_path, max_chars=10000)
        candidate_title = candidate_path.stem

        title_similarity = calculate_title_similarity(
            source_title,
            candidate_title,
        )

        content_similarity = calculate_text_similarity(
            source_content,
            candidate_content,
        )

        duplicate_score = max(
            title_similarity,
            content_similarity,
        )

        item = {
            "path": str(candidate_path.relative_to(OBSIDIAN_VAULT_PATH)),
            "title": candidate_title,
            "title_similarity": round(title_similarity, 4),
            "content_similarity": round(content_similarity, 4),
            "duplicate_score": round(duplicate_score, 4),
        }

        candidates.append(item)

        is_duplicate = (
            title_similarity >= 0.85
            or content_similarity >= threshold
        )

        if is_duplicate:
            matches.append(
                {
                    **item,
                    "recommendation": (
                        "Possível duplicata. Revise antes de mover para a lixeira."
                    ),
                }
            )

    candidates.sort(key=lambda item: item["duplicate_score"], reverse=True)
    matches.sort(key=lambda item: item["duplicate_score"], reverse=True)

    return {
        "found": True,
        "source": str(source_path.relative_to(OBSIDIAN_VAULT_PATH)),
        "threshold": threshold,
        "possible_duplicate": len(matches) > 0,
        "matches": matches[:limit],
        "closest_candidates": candidates[:limit],
    }