from __future__ import annotations

from backend.modules.web_access.page_fetcher import fetch_page_text
from backend.modules.web_access.search_ranker import (
    get_source_type,
    rank_web_search_results,
)
from backend.modules.web_access.summary_builder import (
    build_practical_summary,
    build_simple_summary,
    build_usefulness_notes,
)
from backend.modules.web_access.web_models import WebFetchResult, WebSearchResult


def build_helix_application_notes(query: str) -> str:
    query_lower = query.lower()

    if "fastapi" in query_lower and ("router" in query_lower or "apirouter" in query_lower):
        return (
            "- Separar rotas do Helix em arquivos próprios deixa o backend mais organizado.\n"
            "- `/chat` pode ficar em `chat_routes.py`.\n"
            "- `/system` pode ficar em `system_routes.py`.\n"
            "- `/apps` pode ficar em `app_registry_routes.py`.\n"
            "- Futuramente, `/web/search` e `/web/read` poderiam ficar em `web_routes.py`.\n"
        )

    if "pydantic" in query_lower or "basemodel" in query_lower:
        return (
            "- Usar `BaseModel` ajuda a validar entradas dos endpoints do Helix.\n"
            "- Com isso, comandos, mensagens, buscas web e configurações ficam mais previsíveis.\n"
            "- Também melhora a documentação automática do FastAPI.\n"
        )

    if "pathlib" in query_lower:
        return (
            "- `pathlib` pode deixar os módulos de arquivos do Helix mais limpos.\n"
            "- É útil para scanner de projetos, leitura de pastas, Obsidian Vault e manipulação segura de caminhos.\n"
            "- Também reduz gambiarra com string de caminho no Windows. E isso, sinceramente, já é terapia.\n"
        )

    if "react" in query_lower and "hook" in query_lower:
        return (
            "- Hooks podem organizar estados do frontend do Helix, como chat, voz, orb, sistema e modo web.\n"
            "- `useState` pode cuidar de estados simples.\n"
            "- `useEffect` pode buscar status do backend e atualizar painéis.\n"
            "- Hooks customizados podem separar lógica como `useHelixChat`, `useSystemStatus` e `useVoiceMode`.\n"
        )

    return (
        "- Esse conteúdo pode servir como referência técnica para decisões futuras do Helix.\n"
        "- O ideal é transformar o aprendizado em uma melhoria concreta no código, rota, serviço ou arquitetura.\n"
    )


def build_web_page_response(result: WebFetchResult) -> str:
    if not result.ok:
        return (
            "Não consegui acessar essa página com segurança.\n\n"
            f"URL: `{result.url}`\n"
            f"Domínio: `{result.domain or 'desconhecido'}`\n"
            f"Risco: `{result.risk}`\n"
            f"Motivo: {result.reason}"
        )

    title = result.title or "sem título detectado"
    text = result.text or ""
    headings = result.headings or []

    summary_items = build_simple_summary(text, result.domain, max_items=5)
    usefulness_notes = build_usefulness_notes(result)

    response = (
        "Acessei a página em modo somente leitura.\n\n"
        f"URL: `{result.url}`\n"
        f"Domínio: `{result.domain}`\n"
        f"Título: {title}\n"
        f"Bytes lidos: {result.bytes_read}\n\n"
    )

    if headings:
        response += "Seções úteis detectadas:\n"

        for heading in headings[:6]:
            response += f"- {heading}\n"

        response += "\n"

    response += "Resumo limpo:\n"

    for item in summary_items:
        response += f"- {item}\n"

    response += "\nPossível utilidade para o Helix:\n"

    for note in usefulness_notes:
        response += f"- {note}\n"

    return response


def build_web_search_response(query: str, results: list[WebSearchResult]) -> str:
    if not results:
        return (
            "Não encontrei resultados úteis para essa pesquisa.\n\n"
            f"Busca: `{query}`\n\n"
            "Pode ser bloqueio do mecanismo de busca, termo muito genérico ou o HTML da busca mudou. "
            "A internet sendo a internet: uma bagunça com protocolo."
        )

    response = (
        "Pesquisei na web e encontrei estes resultados:\n\n"
        f"Busca: `{query}`\n\n"
    )

    for index, result in enumerate(results, start=1):
        response += f"{index}. **{result.title}**\n"
        response += f"   - Domínio: `{result.domain or 'desconhecido'}`\n"
        response += f"   - URL: `{result.url}`\n"

        if result.snippet:
            response += f"   - Resumo: {result.snippet}\n"

        response += "\n"

    response += "Posso ler/resumir um desses links depois, se você mandar a URL específica."

    return response.strip()


def build_search_and_summary_response(
    query: str,
    results: list[WebSearchResult],
) -> str:
    if not results:
        return build_web_search_response(query, results)

    ranked_results = rank_web_search_results(query, results)
    best = ranked_results[0]

    page_result = fetch_page_text(best.url)

    if not page_result.ok:
        response = (
            "Pesquisei na web, mas não consegui ler a melhor fonte com segurança.\n\n"
            f"Busca: `{query}`\n\n"
            "Melhor resultado encontrado:\n"
            f"- **{best.title}**\n"
            f"- Domínio: `{best.domain or 'desconhecido'}`\n"
            f"- URL: `{best.url}`\n\n"
            f"Motivo da falha ao ler: {page_result.reason}\n\n"
            "Resultados alternativos:\n"
        )

        for index, result in enumerate(ranked_results[1:4], start=1):
            response += (
                f"{index}. **{result.title}** — `{result.domain or 'desconhecido'}`\n"
                f"   - URL: `{result.url}`\n"
            )

        return response.strip()

    summary_items = build_practical_summary(
        page_result.text or "",
        page_result.domain,
        max_items=6,
    )

    source_note = get_source_type(query, best.domain)

    response = (
        "Pesquisei na web e resumi a melhor fonte que encontrei.\n\n"
        f"Busca: `{query}`\n"
        f"Fonte escolhida: **{best.title}**\n"
        f"Tipo de fonte: {source_note}\n"
        f"Domínio: `{best.domain or page_result.domain or 'desconhecido'}`\n"
        f"URL: `{best.url}`\n\n"
        "Resumo:\n"
    )

    for item in summary_items:
        response += f"- {item}\n"

    response += "\nOutras fontes encontradas:\n"

    for index, result in enumerate(ranked_results[1:4], start=1):
        response += (
            f"{index}. **{result.title}** — `{result.domain or 'desconhecido'}`\n"
            f"   - URL: `{result.url}`\n"
        )

    return response.strip()


def build_technical_web_answer(
    query: str,
    results: list[WebSearchResult],
) -> str:
    if not results:
        return build_web_search_response(query, results)

    ranked_results = rank_web_search_results(query, results)
    best = ranked_results[0]

    page_result = fetch_page_text(best.url)

    if not page_result.ok:
        return (
            "Pesquisei na web, achei uma fonte promissora, mas não consegui ler a página com segurança.\n\n"
            f"Busca: `{query}`\n"
            f"Fonte encontrada: **{best.title}**\n"
            f"Domínio: `{best.domain or 'desconhecido'}`\n"
            f"URL: `{best.url}`\n\n"
            f"Motivo: {page_result.reason}"
        )

    summary_items = build_practical_summary(
        page_result.text or "",
        page_result.domain,
        max_items=6,
    )

    source_note = get_source_type(query, best.domain)

    response = (
        "Pesquisei na web e montei uma resposta técnica com base na melhor fonte.\n\n"
        f"Busca: `{query}`\n"
        f"Fonte usada: **{best.title}**\n"
        f"Tipo de fonte: {source_note}\n"
        f"Domínio: `{best.domain or page_result.domain or 'desconhecido'}`\n"
        f"URL: `{best.url}`\n\n"
        "Resumo prático:\n"
    )

    for item in summary_items[:3]:
        response += f"- {item}\n"

    response += "\nPontos importantes:\n"

    for item in summary_items[3:6]:
        response += f"- {item}\n"

    response += "\nComo isso pode se aplicar ao Helix:\n"
    response += build_helix_application_notes(query)

    response += "\nOutras fontes encontradas:\n"

    for index, result in enumerate(ranked_results[1:4], start=1):
        response += (
            f"{index}. **{result.title}** — `{result.domain or 'desconhecido'}`\n"
            f"   - URL: `{result.url}`\n"
        )

    return response.strip()