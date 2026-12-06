from backend.core.obsidian_control import when_enabled
from pathlib import Path

from backend.modules.obsidian.obsidian_config import (
    HELIX_BRAIN_DIR,
    HELIX_LOGS_DIR,
    OBSIDIAN_VAULT_PATH,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.file_utils import read_text_file


def calculate_note_score(note_path: Path, query: str, content: str) -> int:
    score = 0

    query_lower = query.lower()
    title_lower = note_path.stem.lower()
    path_lower = str(note_path).lower()
    content_lower = content.lower()

    if query_lower in title_lower:
        score += 100

    if "\\decisoes\\" in path_lower or "/decisoes/" in path_lower:
        score += 40

    if "\\regras\\" in path_lower or "/regras/" in path_lower:
        score += 35

    if "\\memorias\\" in path_lower or "/memorias/" in path_lower:
        score += 30

    if "\\arquitetura\\" in path_lower or "/arquitetura/" in path_lower:
        score += 25

    if "\\ideias\\" in path_lower or "/ideias/" in path_lower:
        score += 20

    index_titles = [
        "dashboard helix",
        "dasboard helix",
        "decisões técnicas",
        "decisoes tecnicas",
        "regras do sistema",
        "memória principal",
        "memoria principal",
        "status do projeto",
        "ideias futuras",
        "arquitetura do helix",
    ]

    if title_lower in index_titles:
        score -= 25

    if query_lower in content_lower:
        score += 10

    position = content_lower.find(query_lower)

    if position != -1:
        if position < 500:
            score += 10
        elif position < 1500:
            score += 5

    return score


@when_enabled(list)
def search_obsidian_notes(
    query: str,
    limit: int = 10,
    scope: str = "brain",
) -> list[dict]:
    ensure_obsidian_structure()

    clean_query = query.lower().strip()

    if not clean_query:
        return []

    if scope == "brain":
        search_root = HELIX_BRAIN_DIR
    elif scope == "logs":
        search_root = HELIX_LOGS_DIR
    else:
        search_root = OBSIDIAN_VAULT_PATH

    results = []

    for note_path in search_root.rglob("*.md"):
        try:
            content = note_path.read_text(encoding="utf-8")
        except Exception:
            continue

        title = note_path.stem
        content_lower = content.lower()
        title_lower = title.lower()

        if clean_query not in title_lower and clean_query not in content_lower:
            continue

        index = content_lower.find(clean_query)

        if index == -1:
            snippet = content[:300]
        else:
            start = max(index - 120, 0)
            end = min(index + 300, len(content))
            snippet = content[start:end]

        score = calculate_note_score(note_path, clean_query, content)

        results.append(
            {
                "title": title,
                "path": str(note_path.relative_to(OBSIDIAN_VAULT_PATH)),
                "scope": scope,
                "score": score,
                "snippet": snippet.strip(),
            }
        )

    results.sort(key=lambda item: item["score"], reverse=True)

    return results[:limit]


@when_enabled(lambda: {"found": False, "error": "Integração com o Obsidian pausada."})
def read_obsidian_note_by_path(
    relative_path: str,
    max_chars: int = 3000,
) -> dict:
    ensure_obsidian_structure()

    note_path = OBSIDIAN_VAULT_PATH / relative_path

    if not note_path.exists():
        return {
            "found": False,
            "error": "Nota não encontrada.",
        }

    if note_path.suffix.lower() != ".md":
        return {
            "found": False,
            "error": "O arquivo não é uma nota Markdown.",
        }

    content = read_text_file(note_path, max_chars=max_chars)

    return {
        "found": True,
        "title": note_path.stem,
        "path": str(note_path.relative_to(OBSIDIAN_VAULT_PATH)),
        "content": content,
    }