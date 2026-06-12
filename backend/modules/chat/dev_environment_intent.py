from __future__ import annotations

from backend.services.dev_environment_service import (
    generate_dev_environment_report,
    save_dev_environment_report_to_obsidian,
)


def should_save_dev_environment_report(message: str) -> bool:
    text = message.lower().strip()

    keywords = [
        "salve no obsidian",
        "salvar no obsidian",
        "salva no obsidian",
        "registre no obsidian",
        "registrar no obsidian",
        "crie uma nota",
        "criar uma nota",
        "gere uma nota",
        "gerar uma nota",
        "salve esse relatório",
        "salvar esse relatório",
        "salve o relatório",
        "salvar o relatório",
    ]

    return any(keyword in text for keyword in keywords)


def is_dev_environment_question(message: str) -> bool:
    text = message.lower().strip()

    keywords = [
        "analise meu ambiente de desenvolvimento",
        "analisar meu ambiente de desenvolvimento",
        "analisa meu ambiente de desenvolvimento",
        "ambiente de desenvolvimento",
        "meu vscode",
        "meu vs code",
        "minhas extensões",
        "minhas extensoes",
        "extensões do vscode",
        "extensoes do vscode",
        "extensões do vs code",
        "extensoes do vs code",
        "quais extensões devo manter",
        "quais extensoes devo manter",
        "quais extensões devo apagar",
        "quais extensoes devo apagar",
        "analise minhas ferramentas",
        "analisar minhas ferramentas",
        "ferramentas de desenvolvimento",
        "meus projetos",
        "encontre meus projetos",
        "analise meus projetos",
        "scanner de desenvolvimento",
        "dev scanner",
    ]

    return any(keyword in text for keyword in keywords)


def build_dev_environment_response(save_to_obsidian: bool = False) -> str:
    report = generate_dev_environment_report()

    vscode = report.get("vscode", {})
    projects = report.get("projects", {})

    extensions = vscode.get("extensions", {})
    essential = extensions.get("essential", [])
    useful = extensions.get("useful", [])
    database = extensions.get("database", [])
    theme_or_visual = extensions.get("theme_or_visual", [])
    review = extensions.get("review", [])
    unknown = extensions.get("unknown", [])

    project_list = projects.get("projects", [])

    response = "Fiz uma análise inicial do seu ambiente de desenvolvimento. Nada foi apagado ou alterado.\n\n"

    response += "## VS Code\n\n"
    response += f"- Extensões encontradas: {vscode.get('count', 0)}\n"
    response += f"- Fonte: {vscode.get('source')}\n"
    response += f"- Essenciais detectadas: {len(essential)}\n"
    response += f"- Úteis/opcionais: {len(useful)}\n"
    response += f"- Banco de dados: {len(database)}\n"
    response += f"- Temas/visuais: {len(theme_or_visual)}\n"
    response += f"- Para revisar: {len(review)}\n"
    response += f"- Desconhecidas: {len(unknown)}\n\n"

    if review:
        response += "### Extensões que eu revisaria primeiro\n\n"

        for item in review[:10]:
            response += f"- `{item.get('id')}` — {item.get('reason')}\n"

        response += "\n"

    if unknown:
        response += "### Extensões não classificadas automaticamente\n\n"

        for item in unknown[:10]:
            response += f"- `{item.get('id')}` — {item.get('reason')}\n"

        response += "\n"

    response += "## Projetos encontrados\n\n"
    response += f"- Projetos detectados: {projects.get('count', 0)}\n\n"

    if project_list:
        response += "### Principais projetos\n\n"

        for project in project_list[:10]:
            technologies = ", ".join(project.get("technologies", [])) or "não identificado"

            response += (
                f"- **{project.get('name')}**\n"
                f"  - Caminho: `{project.get('path')}`\n"
                f"  - Tecnologias: {technologies}\n"
            )

            recommendations = project.get("recommendations", [])

            if recommendations:
                response += f"  - Sugestão: {recommendations[0]}\n"

        response += "\n"

    response += "## Minha leitura inicial\n\n"
    response += (
        "- Seu VS Code tem bastante coisa instalada. Vale fazer uma revisão com calma.\n"
        "- Eu não recomendo apagar nada agora. Primeiro precisamos separar o que é essencial, útil, visual e realmente desnecessário.\n"
        "- O Helix já consegue detectar projetos e tecnologias, então dá para evoluir isso para um relatório no Obsidian.\n"
        "- Próximo passo recomendado: gerar uma lista detalhada das extensões para revisar.\n\n"
    )

    response += (
        "Modo seguro ativado: eu só analisei. Nenhuma extensão foi removida, nenhum projeto foi alterado, "
        "e nenhum arquivo foi apagado. O aspirador inteligente continua com freio de mão puxado."
    )

    if save_to_obsidian:
        note_path = save_dev_environment_report_to_obsidian(report)

        if note_path:
            response += f"\n\nRelatório salvo no Obsidian em:\n`{note_path}`"
        else:
            response += "\n\nTentei salvar o relatório no Obsidian, mas algo falhou no caminho."

    return response