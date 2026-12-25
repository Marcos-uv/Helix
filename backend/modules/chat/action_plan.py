from __future__ import annotations

from backend.modules.commands.command_executor import execute_command
from backend.core.command_safety import check_command_safety
from backend.modules.obsidian.log_writer import log_command_to_obsidian
from backend.modules.chat.dev_environment_intent import build_dev_environment_response


def build_simple_action_plan(user_message: str) -> dict | None:
    text = user_message.lower().strip()

    helix_dev_keywords = [
        "quero programar",
        "bora programar",
        "mexer no helix",
        "trabalhar no helix",
        "prepara o ambiente do helix",
        "prepara meu ambiente",
        "prepara uma sessão de desenvolvimento",
        "prepara uma sessao de desenvolvimento",
        "modo programação",
        "modo programacao",
        "modo workspace",
        "workspace",
        "abrir o helix",
        "abrir workspace do helix",
        "hora de trabalhar",
        "quero trabalhar no helix",
        "vamos mexer no helix",
        "vamos programar o helix",
        "prepara meu ambiente pra programar",
        "prepara meu ambiente para programar",
    ]

    if any(keyword in text for keyword in helix_dev_keywords):
        return {
            "intent": "helix_dev_session",
            "confidence": 0.92,
            "reason": "Preparar ambiente de desenvolvimento do Helix.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para trabalhar no código.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para consultar contexto e registrar decisões.",
                },
                {
                    "action": "open",
                    "target": "pgAdmin 4",
                    "description": "Abrir pgAdmin 4 para acompanhar o PostgreSQL.",
                },
                {
                    "action": "open",
                    "target": "Opera GX",
                    "description": "Abrir Opera GX para pesquisa e painel.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/app",
                    "description": "Abrir painel web do Helix.",
                },
            ],
        }

    backend_debug_keywords = [
        "debug do backend",
        "debugar backend",
        "debugar o backend",
        "sessão de debug do backend",
        "sessao de debug do backend",
        "prepara debug do backend",
        "prepara uma sessão de debug",
        "prepara uma sessao de debug",
        "investigar erro no backend",
        "corrigir erro no backend",
        "revisar backend",
        "mexer no backend",
        "trabalhar no backend",
        "erro no fastapi",
        "debug fastapi",
        "debug do fastapi",
    ]

    if any(keyword in text for keyword in backend_debug_keywords):
        return {
            "intent": "backend_debug_session",
            "confidence": 0.9,
            "reason": "Preparar sessão de debug do backend.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para revisar o backend.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para consultar decisões e histórico técnico.",
                },
                {
                    "action": "open",
                    "target": "pgAdmin 4",
                    "description": "Abrir pgAdmin 4 para verificar o PostgreSQL.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/docs",
                    "description": "Abrir documentação Swagger/FastAPI.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/app",
                    "description": "Abrir painel web do Helix.",
                },
            ],
        }

    frontend_keywords = [
        "frontend",
        "front-end",
        "front end",
        "mexer no frontend",
        "mexer no front-end",
        "mexer no front end",
        "trabalhar no frontend",
        "trabalhar no front-end",
        "trabalhar no front end",
        "revisar frontend",
        "revisar front-end",
        "corrigir frontend",
        "corrigir front-end",
        "debug do frontend",
        "debugar frontend",
        "debugar o frontend",
        "mexer na interface",
        "trabalhar na interface",
        "corrigir interface",
        "ajustar interface",
        "melhorar interface",
        "mexer no visual",
        "ajustar visual",
        "melhorar visual",
        "mexer no orb",
        "ajustar orb",
        "melhorar o orb",
        "mexer no dashboard",
        "ajustar dashboard",
        "melhorar dashboard",
        "trabalhar no comand center",
        "trabalhar no command center",
        "mexer na tela",
        "ajustar tela",
        "melhorar tela",
        "mexer no css",
        "mexer no html",
        "mexer no javascript",
        "mexer no js",
    ]

    if any(keyword in text for keyword in frontend_keywords):
        return {
            "intent": "frontend_work_session",
            "confidence": 0.92,
            "reason": "Preparar sessão de trabalho no frontend/interface.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para editar HTML, CSS e JavaScript.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para consultar referências visuais e decisões.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/app",
                    "description": "Abrir painel web do Helix para testar a interface.",
                },
            ],
        }

    database_keywords = [
        "mexer no banco",
        "trabalhar no banco",
        "ver banco",
        "abrir banco",
        "revisar postgres",
        "revisar postgresql",
        "mexer no postgres",
        "mexer no postgresql",
        "debug do postgres",
        "debug postgres",
        "ver memória do helix",
        "ver memoria do helix",
        "analisar memória",
        "analisar memoria",
        "revisar memória",
        "revisar memoria",
        "consultar postgres",
    ]

    if any(keyword in text for keyword in database_keywords):
        return {
            "intent": "database_work_session",
            "confidence": 0.9,
            "reason": "Preparar sessão de trabalho no PostgreSQL/memória.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "pgAdmin 4",
                    "description": "Abrir pgAdmin 4 para consultar o banco.",
                },
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para revisar models, services e queries.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para comparar memória técnica e decisões salvas.",
                },
            ],
        }

    obsidian_planning_keywords = [
        "planejar no obsidian",
        "abrir planejamento",
        "sessão de planejamento",
        "sessao de planejamento",
        "organizar ideias",
        "organizar o helix",
        "planejar o helix",
        "revisar ideias do helix",
        "ver notas do helix",
        "abrir obsidian para planejar",
        "quero organizar o projeto",
    ]

    if any(keyword in text for keyword in obsidian_planning_keywords):
        return {
            "intent": "obsidian_planning_session",
            "confidence": 0.88,
            "reason": "Preparar sessão de planejamento no Obsidian.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para planejamento e notas do Helix.",
                },
                {
                    "action": "open",
                    "target": "Opera GX",
                    "description": "Abrir Opera GX caso precise pesquisar referências.",
                },
            ],
        }

    code_review_keywords = [
        "revisar código",
        "revisar codigo",
        "fazer code review",
        "code review",
        "analisar código",
        "analisar codigo",
        "ver se o código está bom",
        "ver se o codigo esta bom",
        "revisar arquitetura",
        "analisar arquitetura",
        "procurar problemas no código",
        "procurar problemas no codigo",
        "melhorar qualidade do código",
        "melhorar qualidade do codigo",
    ]

    if any(keyword in text for keyword in code_review_keywords):
        return {
            "intent": "code_review_session",
            "confidence": 0.88,
            "reason": "Preparar sessão de revisão de código.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para revisar o código.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para consultar decisões técnicas e registrar melhorias.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/docs",
                    "description": "Abrir Swagger para revisar endpoints do backend.",
                },
            ],
        }

    if (
        "modo foco" in text
        or "quero focar" in text
        or "modo concentração" in text
        or "modo concentracao" in text
        or "sem distrações" in text
        or "sem distracoes" in text
        or "fecha distrações e deixa só o necessário" in text
        or "fecha distracoes e deixa so o necessario" in text
    ):
        return {
            "intent": "focus_mode",
            "confidence": 0.9,
            "reason": "Ativar modo foco.",
            "requires_confirmation": True,
            "actions": [
                {
                    "action": "close",
                    "target": "discord",
                    "description": "Fechar Discord para reduzir distrações.",
                },
                {
                    "action": "open",
                    "target": "vscode",
                    "description": "Abrir VS Code para trabalho.",
                },
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/app",
                    "description": "Abrir painel do Helix.",
                },
            ],
        }

    if (
        "modo diagnóstico" in text
        or "modo diagnostico" in text
        or "diagnóstico do pc" in text
        or "diagnostico do pc" in text
        or "verifica meu pc" in text
        or "checa meu pc" in text
        or "analise meu pc" in text
        or "analisa meu pc" in text
        or "como está meu pc" in text
        or "como esta meu pc" in text
    ):
        return {
            "intent": "diagnostic_mode",
            "confidence": 0.9,
            "reason": "Abrir ambiente de diagnóstico do PC.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open_url",
                    "target": "http://127.0.0.1:8000/app",
                    "description": "Abrir painel do Helix para visualizar métricas.",
                },
            ],
        }

    if (
        "modo pesquisa" in text
        or "quero pesquisar" in text
        or "prepara pesquisa" in text
        or "ambiente de pesquisa" in text
        or "prepara uma pesquisa" in text
        or "vou pesquisar" in text
    ):
        return {
            "intent": "research_mode",
            "confidence": 0.85,
            "reason": "Preparar ambiente de pesquisa.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "opera",
                    "description": "Abrir Opera GX para pesquisa.",
                },
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para anotações.",
                },
            ],
        }

    study_keywords = [
        "modo estudo",
        "quero estudar",
        "vou estudar",
        "prepara estudo",
        "prepara uma sessão de estudo",
        "prepara uma sessao de estudo",
        "ambiente de estudo",
        "sessão de estudo",
        "sessao de estudo",
    ]

    if any(keyword in text for keyword in study_keywords):
        return {
            "intent": "study_session",
            "confidence": 0.86,
            "reason": "Preparar sessão de estudo.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "obsidian",
                    "description": "Abrir Obsidian para anotações de estudo.",
                },
                {
                    "action": "open",
                    "target": "Opera GX",
                    "description": "Abrir Opera GX para pesquisa.",
                },
                {
                    "action": "open_url",
                    "target": "https://www.google.com",
                    "description": "Abrir Google para pesquisa inicial.",
                },
            ],
        }

    if "relatório de ambiente de desenvolvimento" in text or "relatorio de ambiente de desenvolvimento" in text:
        return {
            "intent": "dev_environment_report",
            "confidence": 0.9,
            "reason": "Gerar relatório do ambiente de desenvolvimento.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "generate_dev_environment_report",
                    "target": None,
                    "description": "Gerar relatório do ambiente de desenvolvimento.",
                }
            ],
        }

    if "fecha o helix" in text or "feche o helix" in text:
        return {
            "intent": "close_helix",
            "confidence": 0.9,
            "reason": "Fechar o Helix completamente.",
            "requires_confirmation": True,
            "actions": [
                {
                    "action": "close",
                    "target": "all_helix_processes",
                    "description": "Fechar todos os processos relacionados ao Helix.",
                }
            ],
        }

    if "reinicia o helix" in text or "reiniciar o helix" in text:
        return {
            "intent": "restart_helix",
            "confidence": 0.9,
            "reason": "Reiniciar o Helix completamente.",
            "requires_confirmation": True,
            "actions": [
                {
                    "action": "restart",
                    "target": "all_helix_processes",
                    "description": "Reiniciar todos os processos relacionados ao Helix.",
                }
            ],
        }

    if "fecha distrações" in text or "fecha distracoes" in text:
        return {
            "intent": "close_distractions",
            "confidence": 0.9,
            "reason": "Fechar distrações comuns.",
            "requires_confirmation": True,
            "actions": [
                {
                    "action": "close",
                    "target": "discord",
                    "description": "Fechar Discord.",
                },
            ],
        }

    if "abre spotify" in text or "abrir spotify" in text:
        return {
            "intent": "open_spotify",
            "confidence": 0.9,
            "reason": "Abrir Spotify para ouvir música enquanto trabalha.",
            "requires_confirmation": False,
            "actions": [
                {
                    "action": "open",
                    "target": "spotify",
                    "description": "Abrir Spotify.",
                },
            ],
        }

    if "fecha spotify" in text or "feche spotify" in text:
        return {
            "intent": "close_spotify",
            "confidence": 0.9,
            "reason": "Fechar Spotify.",
            "requires_confirmation": True,
            "actions": [
                {
                    "action": "close",
                    "target": "spotify",
                    "description": "Fechar Spotify.",
                },
            ],
        }

    return None


def execute_action_plan(
    plan: dict,
    user_message: str,
    user_name: str,
    confirmed: bool = False,
) -> str:
    actions = plan.get("actions", [])

    if not actions:
        return "Não identifiquei ações concretas para executar."

    success_results = []
    pending_results = []
    blocked_results = []
    failed_results = []

    for item in actions:
        action = item.get("action")
        target = item.get("target")
        description = item.get("description", "")

        if not action:
            failed_results.append(f"Ação inválida: `{item}`")
            continue

        if action == "generate_dev_environment_report":
            build_dev_environment_response(save_to_obsidian=False)
            success_results.append(description or "Relatório do ambiente gerado.")
            continue

        if not target:
            failed_results.append(f"Ação sem alvo: `{item}`")
            continue

        safety = check_command_safety(action, target)

        if safety.get("requires_confirmation") and not confirmed:
            pending_results.append(
                f"{description or action} — `{action}` em `{target}`. "
                f"Motivo: {safety.get('reason')}"
            )
            continue

        if not safety.get("allowed"):
            blocked_results.append(
                f"{description or action} — `{action}` em `{target}`. "
                f"Motivo: {safety.get('reason')}"
            )
            continue

        result = execute_command(action, target)

        try:
            log_command_to_obsidian(
                user_message=user_message,
                action=action,
                target=target,
                result=result,
                user_name=user_name,
            )
        except Exception as exc:
            print(f"Erro ao registrar ação do plano no Obsidian: {exc}")

        if result:
            success_results.append(f"{description or action} — {result}")
        else:
            failed_results.append(
                f"{description or action} — tentei executar, mas não recebi retorno."
            )

    title = plan.get("reason") or plan.get("description") or "Plano operacional do Helix"
    response = f"Plano executado: **{title}**\n\n"

    if success_results:
        response += "## Executado\n"

        for item in success_results:
            response += f"- OK: {item}\n"

        response += "\n"

    if pending_results:
        response += "## Aguardando confirmação\n"

        for item in pending_results:
            response += f"- Pendente: {item}\n"

        response += "\n"

    if blocked_results:
        response += "## Bloqueado por segurança\n"

        for item in blocked_results:
            response += f"- Bloqueado: {item}\n"

        response += "\n"

    if failed_results:
        response += "## Falhas ou sem retorno\n"

        for item in failed_results:
            response += f"- Falha: {item}\n"

        response += "\n"

    if not pending_results and not blocked_results and not failed_results:
        response += "Status: ambiente pronto. O laboratório do caos está operacional."

    return response.strip()