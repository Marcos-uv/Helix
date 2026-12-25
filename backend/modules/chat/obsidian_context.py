from __future__ import annotations

from backend.modules.obsidian.note_search import search_obsidian_notes


def build_memory_context(memories: list[str]) -> str:
    if not memories:
        return ""

    memory_context = "\n\nMemórias relevantes do Helix:\n"

    for memory in memories:
        memory_context += f"- {memory}\n"

    return memory_context


def extract_obsidian_search_terms(user_message: str) -> list[str]:
    text = user_message.lower().strip()

    stop_words = {
        "o",
        "a",
        "os",
        "as",
        "um",
        "uma",
        "de",
        "do",
        "da",
        "dos",
        "das",
        "em",
        "no",
        "na",
        "nos",
        "nas",
        "para",
        "por",
        "com",
        "sobre",
        "que",
        "qual",
        "quais",
        "como",
        "ja",
        "já",
        "foi",
        "foram",
        "tem",
        "tenho",
        "temos",
        "me",
        "te",
        "se",
        "isso",
        "projeto",
    }

    priority_terms = [
        "helix",
        "postgres",
        "postgresql",
        "obsidian",
        "memória",
        "memoria",
        "frontend",
        "backend",
        "arquitetura",
        "dashboard",
        "comando",
        "comandos",
        "regra",
        "regras",
        "decisão",
        "decisoes",
        "decisões",
        "erro",
        "erros",
        "log",
        "logs",
    ]

    terms = []

    for term in priority_terms:
        if term in text and term not in terms:
            terms.append(term)

    words = text.replace("?", "").replace(".", "").replace(",", "").split()

    for word in words:
        if word in stop_words:
            continue

        if len(word) < 4:
            continue

        if word not in terms:
            terms.append(word)

    return terms[:6]


def build_obsidian_context(
    user_message: str,
    limit: int = 5,
) -> str:
    search_terms = extract_obsidian_search_terms(user_message)

    if not search_terms:
        return ""

    all_results = []
    seen_paths = set()

    for term in search_terms:
        results = search_obsidian_notes(
            query=term,
            limit=limit,
            scope="brain",
        )

        for result in results:
            path = result.get("path")

            if path in seen_paths:
                continue

            seen_paths.add(path)
            all_results.append(result)

            if len(all_results) >= limit:
                break

        if len(all_results) >= limit:
            break

    if not all_results:
        return ""

    context = "\n\nContexto encontrado no Obsidian:\n"

    for result in all_results:
        title = result.get("title", "Sem título")
        path = result.get("path", "caminho desconhecido")
        score = result.get("score", 0)
        snippet = result.get("snippet", "").strip()

        context += f"\nNota: {title}\n"
        context += f"Caminho: {path}\n"
        context += f"Score: {score}\n"
        context += f"Trecho:\n{snippet}\n"

    return context


def build_obsidian_context_debug(
    user_message: str,
    limit: int = 5,
    scope: str = "brain",
) -> dict:
    search_terms = extract_obsidian_search_terms(user_message)

    all_results = []
    seen_paths = set()

    for term in search_terms:
        results = search_obsidian_notes(
            query=term,
            limit=limit,
            scope=scope,
        )

        for result in results:
            path = result.get("path")

            if path in seen_paths:
                continue

            seen_paths.add(path)

            all_results.append(
                {
                    "matched_term": term,
                    "title": result.get("title", "Sem título"),
                    "path": result.get("path", "caminho desconhecido"),
                    "scope": result.get("scope", scope),
                    "score": result.get("score", 0),
                    "snippet": result.get("snippet", "").strip(),
                }
            )

            if len(all_results) >= limit:
                break

        if len(all_results) >= limit:
            break

    return {
        "query": user_message,
        "scope": scope,
        "search_terms": search_terms,
        "count": len(all_results),
        "results": all_results,
    }