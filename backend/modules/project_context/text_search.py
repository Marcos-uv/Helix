from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.modules.project_context.path_safety import (
    is_ignored_dir,
    is_sensitive_file,
    is_text_like_file,
    normalize_text,
    safe_resolve_path,
)
from backend.modules.project_context.project_config import (
    MAX_LINE_MATCHES_PER_FILE,
    MAX_PROJECT_SEARCH_RESULTS,
    MAX_SEARCH_FILE_BYTES,
)
from backend.modules.project_context.project_resolver import resolve_project_reference


def looks_like_code_symbol(value: str) -> bool:
    """Detecta termos com cara de símbolo/código: SYSTEM_PROMPT, get_provider, main.py etc."""
    value = value.strip()

    if not value:
        return False

    if "`" in value:
        return True

    if re.search(r"\b[A-Z][A-Z0-9_]{2,}\b", value):
        return True

    if re.search(r"\b[a-zA-Z_][\w]*\([^)]*\)", value):
        return True

    if re.search(r"\b[a-zA-Z_][\w]*_[a-zA-Z0-9_]+\b", value):
        return True

    if re.search(r"\b[\w\-/\\]+\.\w+\b", value):
        return True

    return False


def extract_search_query_from_message(message: str) -> str | None:
    """
    Extrai o termo que o usuário quer procurar dentro do projeto.

    Exemplos:
    - "liste os arquivos que tenham SYSTEM_PROMPT" -> SYSTEM_PROMPT
    - "procure `get_provider` no seu código" -> get_provider
    - "onde está handle_web_access_intent?" -> handle_web_access_intent
    """
    original = message.strip()
    lowered = normalize_text(original)

    backtick = re.search(r"`([^`]{2,120})`", original)
    if backtick:
        return backtick.group(1).strip()

    quoted = re.search(r'"([^"]{2,120})"', original) or re.search(
        r"'([^']{2,120})'",
        original,
    )
    if quoted:
        return quoted.group(1).strip()

    patterns = [
        r"(?:algo como|termo|texto|trecho|string|vari[aá]vel|fun[cç][aã]o|classe)\s+([A-Za-z0-9_\-./\\:]{2,120})",
        r"(?:procure|procurar|busque|buscar|encontre|encontrar)\s+([A-Za-z0-9_\-./\\:]{2,120})",
        r"(?:onde est[aá]|onde fica|em quais arquivos aparece|quais arquivos usam|quais arquivos usa)\s+([A-Za-z0-9_\-./\\:]{2,120})",
        r"(?:tenham|tenha|cont[eé]m|contem|usa|usam)\s+([A-Za-z0-9_\-./\\:]{2,120})",
    ]

    stop_words = {
        "no",
        "na",
        "nos",
        "nas",
        "em",
        "dentro",
        "do",
        "da",
        "dos",
        "das",
        "seu",
        "sua",
        "código",
        "codigo",
        "projeto",
        "arquivo",
        "arquivos",
    }

    for pattern in patterns:
        match = re.search(pattern, lowered, flags=re.IGNORECASE)

        if not match:
            continue

        candidate = match.group(1).strip().strip("?.!,;:")
        candidate_parts = [
            part
            for part in candidate.split()
            if part not in stop_words
        ]
        candidate = " ".join(candidate_parts).strip()

        if candidate:
            original_match = re.search(
                re.escape(candidate),
                original,
                flags=re.IGNORECASE,
            )

            if original_match:
                return original_match.group(0).strip().strip("?.!,;:")

            return candidate

    symbol_candidates = re.findall(r"\b[A-Za-z_][A-Za-z0-9_]{2,}\b", original)

    ignored = {
        "liste",
        "lista",
        "listar",
        "arquivos",
        "arquivo",
        "procure",
        "busque",
        "encontre",
        "codigo",
        "código",
        "projeto",
        "helix",
        "onde",
        "esta",
        "está",
        "dentro",
        "tenha",
        "tenham",
        "algo",
        "como",
        "isso",
        "voce",
        "você",
    }

    for candidate in symbol_candidates:
        if candidate.lower() in ignored:
            continue

        if looks_like_code_symbol(candidate) or "_" in candidate or candidate.isupper():
            return candidate

    return None


def search_text_in_project(
    project_path: str | Path,
    query: str,
    max_results: int = MAX_PROJECT_SEARCH_RESULTS,
) -> dict[str, Any]:
    root = safe_resolve_path(project_path)
    query = query.strip()

    if not root.exists() or not root.is_dir():
        return {
            "status": "error",
            "reason": "project_not_found",
            "message": "A pasta do projeto não existe ou não é uma pasta.",
            "path": str(root),
        }

    if len(query) < 2:
        return {
            "status": "error",
            "reason": "query_too_short",
            "message": "O termo de busca é curto demais.",
            "path": str(root),
        }

    query_lower = query.lower()
    matches: list[dict[str, Any]] = []
    scanned_files = 0
    skipped_files = 0

    for path in root.rglob("*"):
        if len(matches) >= max_results:
            break

        if not path.is_file():
            continue

        if is_ignored_dir(path.parent) or is_sensitive_file(path):
            skipped_files += 1
            continue

        if not is_text_like_file(path):
            skipped_files += 1
            continue

        try:
            stat = path.stat()

            if stat.st_size > MAX_SEARCH_FILE_BYTES:
                skipped_files += 1
                continue

            content = path.read_text(encoding="utf-8", errors="replace")
            scanned_files += 1

        except OSError:
            skipped_files += 1
            continue

        if query_lower not in content.lower():
            continue

        line_matches: list[dict[str, Any]] = []

        for index, line in enumerate(content.splitlines(), start=1):
            if query_lower in line.lower():
                clean_line = line.strip()

                if len(clean_line) > 220:
                    clean_line = clean_line[:220].rstrip() + "..."

                line_matches.append(
                    {
                        "line": index,
                        "content": clean_line,
                    }
                )

            if len(line_matches) >= MAX_LINE_MATCHES_PER_FILE:
                break

        try:
            relative_path = str(path.relative_to(root))
        except ValueError:
            relative_path = str(path)

        matches.append(
            {
                "relative_path": relative_path,
                "size_kb": round(stat.st_size / 1024, 2),
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(
                    timespec="seconds"
                ),
                "line_matches": line_matches,
            }
        )

    return {
        "status": "ok",
        "path": str(root),
        "query": query,
        "matches": matches,
        "counts": {
            "matches": len(matches),
            "scanned_files": scanned_files,
            "skipped_files": skipped_files,
        },
        "truncated": len(matches) >= max_results,
    }


def build_project_text_search_response(
    message: str,
    path: str | None = None,
) -> str:
    project = resolve_project_reference(message=message, path=path)
    query = extract_search_query_from_message(message)

    if not query:
        return (
            "Entendi que você quer procurar algo no meu código, mas não identifiquei exatamente o termo.\n\n"
            "Exemplos:\n"
            "- `procure SYSTEM_PROMPT no seu código`\n"
            "- `liste os arquivos que usam get_provider`\n"
            "- `onde está handle_web_access_intent?`"
        )

    result = search_text_in_project(project.path, query)

    if result.get("status") != "ok":
        return (
            "Tentei procurar no projeto, mas não consegui concluir a busca.\n\n"
            f"- Projeto: **{project.name}**\n"
            f"- Caminho: `{project.path}`\n"
            f"- Termo: `{query}`\n"
            f"- Motivo: {result.get('message') or result.get('reason')}"
        )

    matches = result.get("matches", [])
    counts = result.get("counts", {})

    if not matches:
        return (
            f"Procurei por `{query}` no projeto **{project.name}**, mas não encontrei nada.\n\n"
            f"- Caminho: `{project.path}`\n"
            f"- Arquivos analisados: `{counts.get('scanned_files', 0)}`\n"
            f"- Arquivos ignorados por segurança/tipo/tamanho: `{counts.get('skipped_files', 0)}`\n\n"
            "Pelo menos agora eu procurei de verdade, não dei aquela resposta de NPC perdido."
        )

    response = "## Busca no código do projeto\n\n"
    response += f"- Projeto: **{project.name}**\n"
    response += f"- Caminho: `{project.path}`\n"
    response += f"- Termo procurado: `{query}`\n"
    response += f"- Arquivos com ocorrência: `{counts.get('matches', len(matches))}`\n"
    response += f"- Arquivos analisados: `{counts.get('scanned_files', 0)}`\n"
    response += f"- Arquivos ignorados: `{counts.get('skipped_files', 0)}`\n\n"

    response += "## Arquivos encontrados\n\n"

    for item in matches[:25]:
        response += f"- `{item.get('relative_path')}` — {item.get('size_kb')} KB\n"

        for line_match in item.get("line_matches", [])[:MAX_LINE_MATCHES_PER_FILE]:
            line_number = line_match.get("line")
            content = line_match.get("content", "")
            response += f"  - linha {line_number}: `{content}`\n"

    if result.get("truncated") or len(matches) > 25:
        response += (
            "\n> Observação: mostrei os primeiros resultados para não transformar o chat "
            "num pergaminho medieval.\n"
        )

    return response.strip()