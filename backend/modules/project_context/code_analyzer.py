from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.modules.project_context.code_summary import summarize_code_content
from backend.modules.project_context.file_reader import resolve_requested_project_file


def analyze_python_code_quality(relative_path: str, content: str) -> dict[str, Any]:
    """Faz uma análise heurística simples do código Python sem depender da IA."""
    lines = content.splitlines()
    stripped_lines = [line.strip() for line in lines]

    imports = [
        line
        for line in stripped_lines
        if line.startswith(("import ", "from "))
    ]
    functions = [
        line
        for line in stripped_lines
        if line.startswith(("def ", "async def "))
    ]
    classes = [
        line
        for line in stripped_lines
        if line.startswith("class ")
    ]
    routes = [
        line
        for line in stripped_lines
        if line.startswith(("@app.", "@router."))
    ]

    has_fastapi_app = "FastAPI(" in content
    has_middleware = "add_middleware" in content
    has_static_files = "StaticFiles" in content or "app.mount" in content
    has_db_dependency = "Depends(get_db)" in content or "Session = Depends" in content
    has_try_except = "try:" in content and "except" in content
    has_traceback = "traceback" in content
    has_large_prompt = "SYSTEM_PROMPT" in content and len(content) > 8000
    has_business_logic = len(functions) >= 5 or len(routes) >= 5
    has_direct_provider_call = "get_provider" in content or "generate_response" in content
    has_router_include = "include_router" in content

    strengths: list[str] = []
    warnings: list[str] = []
    suggestions: list[str] = []

    if has_fastapi_app:
        strengths.append("O arquivo configura claramente uma aplicação FastAPI.")

    if has_middleware:
        strengths.append(
            "Há configuração de middleware, o que indica preocupação com comportamento global da API."
        )

    if has_static_files:
        strengths.append(
            "O frontend está sendo servido pelo backend, útil para desenvolvimento local."
        )

    if has_db_dependency:
        strengths.append(
            "As rotas usam dependência de banco, mantendo o acesso ao DB integrado ao FastAPI."
        )

    if routes:
        strengths.append(
            f"As rotas principais estão declaradas de forma visível (`{len(routes)}` decorator(s) detectado(s))."
        )

    if len(lines) > 220:
        warnings.append(
            "O arquivo está começando a ficar grande para um ponto de entrada. Pode virar um 'main.py faz-tudo'."
        )

    if has_large_prompt:
        warnings.append(
            "Existe prompt grande ou lógica de conversa dentro do arquivo; isso costuma ficar melhor em service/config separado."
        )

    if has_business_logic and has_direct_provider_call:
        warnings.append(
            "O arquivo mistura entrada da API com regra de negócio/chamada de IA. Funciona, mas reduz manutenção."
        )

    if has_try_except and has_traceback:
        warnings.append(
            "Há tratamento amplo de erro com traceback. Bom para debug, mas em produção precisa resposta mais controlada/logging melhor."
        )

    if not has_router_include and len(routes) >= 5:
        warnings.append(
            "Várias rotas estão concentradas no main.py. É melhor dividir por routers quando o projeto cresce."
        )

    if not warnings:
        warnings.append(
            "Não vi sinais graves pelo scanner heurístico. Mesmo assim, vale revisar organização por camadas."
        )

    suggestions.append(
        "Manter o `main.py` como ponto de montagem da aplicação: app, middlewares, routers e startup."
    )
    suggestions.append(
        "Mover lógica pesada para `backend/services/` e contratos para `backend/schemas/`."
    )
    suggestions.append(
        "Separar rotas por domínio em `backend/api/`, por exemplo chat, system, voice, apps e projects."
    )
    suggestions.append(
        "Evitar prompts longos e regras complexas direto no main; deixar isso em serviços/configurações."
    )

    if "main.py" in relative_path.replace("\\", "/").lower():
        suggestions.append(
            "Para o Helix, o ideal é o `backend/main.py` virar só o painel de entrada, não o cérebro inteiro."
        )

    score = 80
    score -= max(0, len(lines) - 180) // 20 * 3
    score -= 8 if has_large_prompt else 0
    score -= 8 if has_business_logic and has_direct_provider_call else 0
    score -= 6 if not has_router_include and len(routes) >= 5 else 0
    score = max(35, min(95, score))

    return {
        "lines": len(lines),
        "imports": len(imports),
        "functions": len(functions),
        "classes": len(classes),
        "routes": len(routes),
        "score": score,
        "strengths": strengths,
        "warnings": warnings,
        "suggestions": suggestions,
    }


def analyze_generic_code_quality(relative_path: str, content: str) -> dict[str, Any]:
    suffix = Path(relative_path).suffix.lower()
    lines = content.splitlines()

    if suffix == ".py":
        return analyze_python_code_quality(relative_path, content)

    strengths = ["Arquivo textual legível e acessível pelo scanner do projeto."]
    warnings = []
    suggestions = [
        "Revisar organização, responsabilidade do arquivo e tamanho conforme o papel dele no projeto."
    ]

    if len(lines) > 300:
        warnings.append("Arquivo grande; pode estar acumulando responsabilidades demais.")
    else:
        warnings.append("Nenhum alerta estrutural forte detectado pela análise genérica.")

    return {
        "lines": len(lines),
        "imports": 0,
        "functions": 0,
        "classes": 0,
        "routes": 0,
        "score": 75,
        "strengths": strengths,
        "warnings": warnings,
        "suggestions": suggestions,
    }


def build_project_file_analysis_response(
    message: str,
    path: str | None = None,
) -> str:
    resolved = resolve_requested_project_file(message, path=path)

    if resolved.get("status") == "multiple_matches":
        options = "\n".join(
            f"- `{item.get('relative_path')}`"
            for item in resolved.get("matches", [])
        )

        return (
            f"Encontrei mais de um arquivo parecido com `{resolved.get('file_ref')}`.\n\n"
            f"{options}\n\n"
            "Me diga o caminho exato para eu opinar sem bancar a vidente de repositório."
        )

    if resolved.get("status") != "ok":
        return (
            "Não consegui analisar o arquivo.\n\n"
            f"- Motivo: {resolved.get('message') or resolved.get('reason')}"
        )

    project = resolved["project"]
    read = resolved["read"]
    relative_path = read.get("relative_path", "arquivo desconhecido")
    content = read.get("content", "")
    analysis = analyze_generic_code_quality(relative_path, content)
    summary = summarize_code_content(relative_path, content)

    response = f"## Minha análise sobre `{relative_path}`\n\n"
    response += f"- Projeto: **{project.name}**\n"
    response += f"- Caminho: `{read.get('path')}`\n"
    response += f"- Tamanho: `{read.get('size_kb')} KB`\n"
    response += f"- Linhas: `{analysis.get('lines')}`\n"
    response += f"- Nota heurística de organização: `{analysis.get('score')}/100`\n\n"

    response += "## O que esse arquivo parece fazer\n\n"
    response += summary + "\n\n"

    response += "## Pontos bons\n\n"
    for item in analysis.get("strengths", [])[:8]:
        response += f"- {item}\n"

    response += "\n## Pontos de atenção\n\n"
    for item in analysis.get("warnings", [])[:8]:
        response += f"- {item}\n"

    response += "\n## Minha opinião direta\n\n"

    score = int(analysis.get("score", 0))

    if score >= 82:
        response += (
            "Está bem encaminhado. Eu manteria a estrutura geral, mas continuaria separando responsabilidades "
            "para o arquivo não virar um painel de controle com síndrome de Deus.\n"
        )

    elif score >= 65:
        response += (
            "Funciona, mas já dá sinais de que precisa ser mantido sob controle. "
            "Não é caso de jogar fora; é caso de extrair responsabilidades aos poucos.\n"
        )

    else:
        response += (
            "Está pesado ou concentrando responsabilidades demais. Eu trataria como candidato a refatoração gradual, "
            "sem sair quebrando tudo com entusiasmo de britadeira.\n"
        )

    response += "\n## Melhorias recomendadas\n\n"
    for item in analysis.get("suggestions", [])[:8]:
        response += f"- {item}\n"

    if read.get("truncated"):
        response += "\n> Observação: a análise usou conteúdo truncado por limite de segurança/tamanho.\n"

    return response.strip()