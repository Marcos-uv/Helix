from __future__ import annotations

from typing import Any

from backend.services.system_detail_service import get_system_detail


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def _find_main_bottleneck(system: dict[str, Any]) -> dict[str, Any]:
    cpu = system.get("cpu") or {}
    memory = system.get("memory") or {}
    storage = system.get("storage") or []
    readiness = system.get("readiness") or {}

    cpu_percent = _safe_float(cpu.get("percent"))
    memory_percent = _safe_float(memory.get("percent"))

    candidates: list[dict[str, Any]] = []

    candidates.append(
        {
            "type": "cpu",
            "name": "CPU",
            "severity": cpu_percent,
            "level": "critical" if cpu_percent >= 92 else "warning" if cpu_percent >= 80 else "normal",
            "summary": f"CPU em {cpu_percent:.0f}% de uso.",
            "impact": "Pode causar travamentos, lentidão e atraso em comandos do Helix.",
            "action": "Verifique processos pesados antes de abrir jogos, IDEs ou modelos locais.",
        }
    )

    candidates.append(
        {
            "type": "memory",
            "name": "Memória RAM",
            "severity": memory_percent,
            "level": "critical" if memory_percent >= 92 else "warning" if memory_percent >= 75 else "normal",
            "summary": f"RAM em {memory_percent:.0f}% de uso.",
            "impact": "Pode gerar lentidão ao alternar janelas, abrir navegador, VS Code, jogos ou Ollama.",
            "action": "Feche apps pesados que não estiver usando. Se o Ollama estiver ativo, ele pode estar puxando RAM.",
        }
    )

    for disk in storage:
        percent = _safe_float(disk.get("percent"))
        mount = disk.get("mount") or disk.get("device") or "Disco"

        candidates.append(
            {
                "type": "storage",
                "name": f"Armazenamento {mount}",
                "severity": percent,
                "level": "critical" if percent >= 92 else "warning" if percent >= 85 else "normal",
                "summary": f"{mount} está com {percent:.0f}% de uso.",
                "impact": "Pode afetar cache, atualizações, downloads, instalação de programas e desempenho geral do Windows.",
                "action": "Priorize limpeza nesse volume antes de instalar jogos, atualizar apps ou rodar tarefas pesadas.",
            }
        )

    if readiness.get("ollama") and memory_percent >= 70:
        candidates.append(
            {
                "type": "ollama",
                "name": "Ollama ativo com RAM alta",
                "severity": memory_percent + 5,
                "level": "warning",
                "summary": "Ollama está ativo enquanto a RAM já está em uso considerável.",
                "impact": "Pode deixar o Helix local mais pesado e reduzir folga para jogos ou multitarefa.",
                "action": "Se for jogar ou usar algo pesado, considere desligar o Ollama temporariamente.",
            }
        )

    candidates.sort(key=lambda item: item["severity"], reverse=True)

    return candidates[0] if candidates else {
        "type": "none",
        "name": "Sistema nominal",
        "severity": 0,
        "level": "normal",
        "summary": "Nenhum gargalo relevante detectado.",
        "impact": "O sistema parece estável no momento.",
        "action": "Nenhuma ação urgente necessária.",
    }


def _build_risks(system: dict[str, Any]) -> list[dict[str, str]]:
    risks: list[dict[str, str]] = []

    cpu = system.get("cpu") or {}
    memory = system.get("memory") or {}
    storage = system.get("storage") or []
    readiness = system.get("readiness") or {}

    cpu_percent = _safe_float(cpu.get("percent"))
    memory_percent = _safe_float(memory.get("percent"))

    if cpu_percent >= 85:
        risks.append(
            {
                "level": "warning",
                "title": "CPU alta",
                "description": "O processador está em uso alto. Isso pode gerar atraso em comandos, travamentos e queda de resposta.",
            }
        )

    if memory_percent >= 85:
        risks.append(
            {
                "level": "warning",
                "title": "RAM em atenção",
                "description": "A RAM está muito usada. Abrir jogo, navegador pesado ou modelo local agora pode deixar o PC engasgado.",
            }
        )
    elif memory_percent >= 70:
        risks.append(
            {
                "level": "info",
                "title": "RAM moderada",
                "description": "A RAM está em uso considerável. Ainda não é caos, mas já não tem tanta folga.",
            }
        )

    for disk in storage:
        percent = _safe_float(disk.get("percent"))
        mount = disk.get("mount") or disk.get("device") or "Disco"

        if percent >= 92:
            risks.append(
                {
                    "level": "critical",
                    "title": f"{mount} crítico",
                    "description": f"{mount} está acima de 92%. Isso pode prejudicar cache, atualização, downloads e estabilidade do Windows.",
                }
            )
        elif percent >= 85:
            risks.append(
                {
                    "level": "warning",
                    "title": f"{mount} quase cheio",
                    "description": f"{mount} está acima de 85%. Ainda dá tempo de agir antes do Windows começar o teatro.",
                }
            )

    if readiness.get("ollama") and memory_percent >= 70:
        risks.append(
            {
                "level": "info",
                "title": "Ollama ativo",
                "description": "Ollama está rodando. Bom para IA local, mas ele pode pesar na RAM dependendo do modelo carregado.",
            }
        )

    if not risks:
        risks.append(
            {
                "level": "ok",
                "title": "Sem riscos relevantes",
                "description": "Nenhum risco importante foi detectado na leitura atual.",
            }
        )

    return risks


def _build_recommended_actions(system: dict[str, Any]) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []

    memory = system.get("memory") or {}
    storage = system.get("storage") or []
    readiness = system.get("readiness") or {}
    processes = system.get("processes") or []

    memory_percent = _safe_float(memory.get("percent"))

    critical_storage = [
        disk for disk in storage
        if _safe_float(disk.get("percent")) >= 92
    ]

    warning_storage = [
        disk for disk in storage
        if 85 <= _safe_float(disk.get("percent")) < 92
    ]

    for disk in critical_storage:
        mount = disk.get("mount") or disk.get("device") or "Disco"

        actions.append(
            {
                "priority": "high",
                "title": f"Limpar {mount}",
                "description": "Esse é o ponto mais urgente. Libere espaço antes de instalar ou atualizar qualquer coisa pesada.",
            }
        )

    for disk in warning_storage:
        mount = disk.get("mount") or disk.get("device") or "Disco"

        actions.append(
            {
                "priority": "medium",
                "title": f"Revisar {mount}",
                "description": "Ainda não é crítico, mas vale mapear arquivos grandes antes que vire problema.",
            }
        )

    heavy_processes = [
        process for process in processes
        if _safe_float(process.get("memory_mb")) >= 700
    ]

    if heavy_processes:
        top_names = ", ".join(
            process.get("name", "processo")
            for process in heavy_processes[:3]
        )

        actions.append(
            {
                "priority": "medium",
                "title": "Revisar apps pesados",
                "description": f"Processos consumindo mais RAM agora: {top_names}. Feche só se você souber que não está usando.",
            }
        )

    if readiness.get("ollama") and memory_percent >= 70:
        actions.append(
            {
                "priority": "medium",
                "title": "Avaliar Ollama",
                "description": "Se for jogar ou abrir algo pesado, desligar o Ollama temporariamente pode liberar recursos.",
            }
        )

    if not actions:
        actions.append(
            {
                "priority": "low",
                "title": "Manter monitoramento",
                "description": "Nenhuma ação urgente necessária. Só continue acompanhando o sistema.",
            }
        )

    return actions


def _build_gaming_readiness(system: dict[str, Any]) -> dict[str, str]:
    cpu = system.get("cpu") or {}
    memory = system.get("memory") or {}
    storage = system.get("storage") or []
    readiness = system.get("readiness") or {}

    cpu_percent = _safe_float(cpu.get("percent"))
    memory_percent = _safe_float(memory.get("percent"))

    max_disk_percent = 0.0

    for disk in storage:
        max_disk_percent = max(max_disk_percent, _safe_float(disk.get("percent")))

    if cpu_percent >= 85:
        return {
            "status": "ruim",
            "summary": "Não é um bom momento para abrir jogo pesado.",
            "reason": "A CPU já está em uso alto.",
        }

    if memory_percent >= 85:
        return {
            "status": "atenção",
            "summary": "Pode rodar, mas há risco de engasgos.",
            "reason": "A RAM está alta. Fechar navegador, VS Code ou Ollama pode ajudar.",
        }

    if readiness.get("ollama") and memory_percent >= 70:
        return {
            "status": "atenção",
            "summary": "Dá para jogar, mas eu fecharia o Ollama antes.",
            "reason": "Ollama ativo com RAM moderada pode reduzir folga para jogos.",
        }

    if max_disk_percent >= 92:
        return {
            "status": "atenção",
            "summary": "Dá para jogar, mas seu armazenamento está pedindo socorro.",
            "reason": "Um dos discos está crítico. Isso pode afetar updates, cache e carregamentos.",
        }

    return {
        "status": "bom",
        "summary": "O PC parece em condição aceitável para jogar.",
        "reason": "CPU e RAM não indicam gargalo grave no momento.",
    }


def _build_helix_readiness(system: dict[str, Any]) -> dict[str, str]:
    memory = system.get("memory") or {}
    readiness = system.get("readiness") or {}

    memory_percent = _safe_float(memory.get("percent"))

    if not readiness.get("backend"):
        return {
            "status": "offline",
            "summary": "Backend do Helix não está pronto.",
            "reason": "Sem backend, o Helix vira só decoração cyberpunk. Bonito, mas inútil.",
        }

    if memory_percent >= 90:
        return {
            "status": "atenção",
            "summary": "Helix está funcional, mas com pouca folga de RAM.",
            "reason": "A memória está muito usada. Recursos com IA local podem ficar lentos.",
        }

    if readiness.get("ollama") and readiness.get("database"):
        return {
            "status": "bom",
            "summary": "Helix está em boa condição operacional.",
            "reason": "Backend, PostgreSQL e Ollama aparecem ativos.",
        }

    if readiness.get("database"):
        return {
            "status": "parcial",
            "summary": "Helix está funcional, mas nem todos os módulos estão ativos.",
            "reason": "PostgreSQL está online, mas Ollama ou outros serviços podem não estar disponíveis.",
        }

    return {
        "status": "parcial",
        "summary": "Helix está parcialmente operacional.",
        "reason": "Alguns serviços ainda não foram detectados como ativos.",
    }


def get_system_diagnostic() -> dict[str, Any]:
    system = get_system_detail()

    bottleneck = _find_main_bottleneck(system)
    risks = _build_risks(system)
    actions = _build_recommended_actions(system)
    gaming = _build_gaming_readiness(system)
    helix = _build_helix_readiness(system)

    summary = (
        f"Gargalo principal: {bottleneck['name']}. "
        f"{bottleneck['summary']} "
        f"Ação recomendada: {bottleneck['action']}"
    )

    return {
        "summary": summary,
        "main_bottleneck": bottleneck,
        "risks": risks,
        "recommended_actions": actions,
        "gaming_readiness": gaming,
        "helix_readiness": helix,
        "source_status": system.get("status"),
        "generated_at": system.get("generated_at"),
    }