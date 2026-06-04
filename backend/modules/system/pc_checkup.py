from backend.modules.system.system_metrics import get_system_metrics
from backend.modules.system.health_analyzer import get_system_diagnostic
from backend.modules.system.storage_scanner import (
    scan_storage_map,
    scan_storage_usage,
)


def run_automatic_pc_checkup(
    drive_path: str = "C:/",
    low_free_space_gb: float = 30,
) -> dict:
    metrics = get_system_metrics()
    diagnostic = get_system_diagnostic()

    disk = metrics.get("disk", {})
    storage_devices = metrics.get("storage_devices", [])
    processes = metrics.get("processes", {})

    disk_percent = disk.get("percent", 0)
    disk_free_gb = disk.get("free_gb", 0)

    status = "good"
    status_label = "bom"

    alerts = []
    recommendations = []
    actions_taken = []
    next_steps = []

    storage_map = None
    storage_scan = None

    if disk_free_gb <= low_free_space_gb or disk_percent >= 85:
        status = "warning"
        status_label = "atenção"

        if disk_percent >= 90:
            status = "critical"
            status_label = "crítico"

        alerts.append(
            f"O disco principal está com pouco espaço: {disk_free_gb} GB livres, {disk_percent}% usado."
        )

        recommendations.append(
            "Recomendo manter pelo menos 30 GB livres no C:, idealmente 50 GB para Windows, caches, updates e o Helix."
        )

        storage_map = scan_storage_map(
            root_path=drive_path,
            max_depth=2,
            max_children_per_folder=30,
            max_files_per_folder=3000,
            min_size_gb=0.5,
        )

        storage_scan = scan_storage_usage()

        actions_taken.append(
            "Executei scanner médio de armazenamento porque o C: está com pouco espaço."
        )

    else:
        actions_taken.append(
            "Não executei scanner médio porque o espaço livre do disco principal está aceitável."
        )

    memory = metrics.get("memory", {})
    memory_percent = memory.get("percent", 0)

    if memory_percent >= 85:
        if status != "critical":
            status = "warning"
            status_label = "atenção"

        alerts.append(f"Uso de RAM elevado: {memory_percent}% em uso.")

        recommendations.append(
            "Se o PC ficar pesado, revise navegador, Obsidian, Postgres, Discord e modelos locais como Ollama."
        )

    cpu = metrics.get("cpu", {})
    cpu_percent = cpu.get("percent", 0)

    if cpu_percent >= 85:
        if status != "critical":
            status = "warning"
            status_label = "atenção"

        alerts.append(f"Uso de CPU elevado no momento: {cpu_percent}%.")

        recommendations.append(
            "Verifique se há algum processo pesado em execução antes de iniciar tarefas grandes."
        )

    if processes.get("Ollama"):
        recommendations.append(
            "Ollama está rodando. Se não estiver usando IA local agora, fechar o Ollama pode liberar RAM."
        )

    if processes.get("Postgres"):
        recommendations.append(
            "Postgres está rodando. Isso é esperado para o Helix, mas ele consome recursos em segundo plano."
        )

    if processes.get("Obsidian"):
        actions_taken.append(
            "Obsidian está aberto. Bom para integração com o Helix Brain/Logs."
        )

    for device in storage_devices:
        for volume in device.get("volumes", []):
            drive = volume.get("drive_letter")
            used_percent = volume.get("used_percent", 0)
            free_gb = volume.get("free_gb", 0)

            if used_percent >= 90:
                status = "critical"
                status_label = "crítico"
                alerts.append(
                    f"Unidade {drive} está crítica: {used_percent}% usado, {free_gb} GB livres."
                )

            elif used_percent >= 80:
                if status != "critical":
                    status = "warning"
                    status_label = "atenção"

                alerts.append(
                    f"Unidade {drive} está com uso alto: {used_percent}% usado, {free_gb} GB livres."
                )

    storage_findings = []

    if storage_map:
        largest_folders = storage_map.get("largest_folders", [])

        for folder in largest_folders[:10]:
            storage_findings.append(
                {
                    "path": folder.get("path"),
                    "size_gb": folder.get("size_gb"),
                    "risk": folder.get("risk"),
                    "category": folder.get("category"),
                    "suggestion": folder.get("suggestion"),
                    "stopped_early": folder.get("stopped_early"),
                }
            )

        for folder in largest_folders[:5]:
            path = folder.get("path")
            size_gb = folder.get("size_gb", 0)
            risk = folder.get("risk")

            if risk == "high":
                recommendations.append(
                    f"Não mexer manualmente em {path}. Use ferramenta oficial, desinstalador ou análise guiada."
                )
            elif size_gb >= 1:
                recommendations.append(
                    f"Investigar {path}: ocupa aproximadamente {size_gb} GB e pode ter potencial de limpeza."
                )

    if disk_free_gb <= low_free_space_gb:
        next_steps.append(
            "Investigar as maiores pastas apontadas pelo scanner médio."
        )
        next_steps.append(
            "Rodar auditoria específica em uma pasta suspeita, por exemplo: C:\\Users\\usuario\\AppData\\Local"
        )
        next_steps.append(
            "Rodar auditoria completa pesada apenas quando necessário, pois pode demorar vários minutos."
        )

    if not alerts:
        summary = "O PC parece saudável no momento. Nenhum alerta importante encontrado."
    elif status == "critical":
        summary = "O PC tem pontos críticos que merecem atenção, principalmente armazenamento."
    else:
        summary = "O PC está funcional, mas há pontos de atenção."

    recommendations = list(dict.fromkeys(recommendations))
    alerts = list(dict.fromkeys(alerts))
    actions_taken = list(dict.fromkeys(actions_taken))
    next_steps = list(dict.fromkeys(next_steps))

    return {
        "mode": "automatic_pc_checkup",
        "message": "Check-up automático executado.",
        "status": status,
        "status_label": status_label,
        "summary": summary,
        "alerts": alerts,
        "recommendations": recommendations,
        "actions_taken": actions_taken,
        "next_steps": next_steps,
        "storage_findings": storage_findings,
        "metrics": metrics,
        "diagnostic": diagnostic,
        "storage_map": storage_map,
        "storage_scan": storage_scan,
        "note": (
            "Este check-up é leve/médio. Ele só executa scanner de armazenamento "
            "quando detecta pouco espaço no disco principal."
        ),
    }