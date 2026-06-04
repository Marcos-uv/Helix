from backend.modules.system.system_metrics import get_system_metrics


def analyze_system_health(metrics: dict) -> dict:
    alerts = []
    recommendations = []

    cpu = metrics.get("cpu", {})
    memory = metrics.get("memory", {})
    disk = metrics.get("disk", {})
    storage_devices = metrics.get("storage_devices", [])
    processes = metrics.get("processes", {})

    cpu_percent = cpu.get("percent", 0)
    memory_percent = memory.get("percent", 0)
    disk_percent = disk.get("percent", 0)

    status = "good"

    if cpu_percent >= 90:
        status = "critical"
        alerts.append("CPU em uso muito alto.")
        recommendations.append("Verifique processos pesados ou travados.")
    elif cpu_percent >= 75:
        if status != "critical":
            status = "warning"
        alerts.append("CPU em uso elevado.")
        recommendations.append("Evite abrir tarefas pesadas ao mesmo tempo.")

    if memory_percent >= 90:
        status = "critical"
        alerts.append("Memória RAM em nível crítico.")
        recommendations.append(
            "Feche programas pesados ou evite iniciar Ollama/modelos locais agora."
        )
    elif memory_percent >= 75:
        if status != "critical":
            status = "warning"
        alerts.append("Memória RAM em uso alto.")
        recommendations.append(
            "Monitore navegador, Discord, Obsidian, Postgres e possíveis modelos locais."
        )

    if disk_percent >= 90:
        status = "critical"
        alerts.append("Disco principal está quase cheio.")
        recommendations.append(
            "Libere espaço no disco C:. Idealmente deixe pelo menos 30 a 50 GB livres."
        )
    elif disk_percent >= 80:
        if status != "critical":
            status = "warning"
        alerts.append("Disco principal está com uso elevado.")
        recommendations.append("Comece uma limpeza preventiva no disco principal.")

    storage_summary = []

    for device in storage_devices:
        kind = device.get("kind", "Desconhecido")
        name = device.get("name", "Dispositivo desconhecido")
        health = device.get("health_status", "Unknown")
        bus = device.get("bus_type", "Unknown")
        volumes = device.get("volumes", [])

        device_status = "good"
        device_alerts = []

        if str(health).lower() != "healthy":
            device_status = "warning"
            alerts.append(f"{kind} {name} não está marcado como saudável.")
            device_alerts.append(f"Saúde reportada: {health}")

        for volume in volumes:
            drive = volume.get("drive_letter", "?")
            used_percent = volume.get("used_percent", 0)
            free_gb = volume.get("free_gb", 0)

            if used_percent >= 90:
                device_status = "critical"
                status = "critical"
                alerts.append(f"Unidade {drive} está quase cheia: {used_percent}% usado.")
                recommendations.append(
                    f"Libere espaço na unidade {drive}. Espaço livre atual: {free_gb} GB."
                )
                device_alerts.append(f"{drive} crítico: {used_percent}% usado.")

            elif used_percent >= 80:
                if device_status != "critical":
                    device_status = "warning"
                if status != "critical":
                    status = "warning"
                alerts.append(f"Unidade {drive} está com uso elevado: {used_percent}% usado.")
                recommendations.append(f"Considere limpar ou mover arquivos da unidade {drive}.")
                device_alerts.append(f"{drive} alto uso: {used_percent}% usado.")

        storage_summary.append(
            {
                "name": name,
                "kind": kind,
                "bus_type": bus,
                "health_status": health,
                "status": device_status,
                "volumes": volumes,
                "alerts": device_alerts,
            }
        )

    running_processes = [
        name for name, is_running in processes.items() if is_running
    ]

    stopped_processes = [
        name for name, is_running in processes.items() if not is_running
    ]

    if processes.get("Ollama") and memory_percent >= 70:
        if status != "critical":
            status = "warning"
        alerts.append("Ollama está aberto com RAM relativamente alta.")
        recommendations.append(
            "Se o PC ficar pesado, considere fechar o Ollama quando não estiver usando."
        )

    if processes.get("Postgres"):
        recommendations.append(
            "Postgres está ativo. Isso é esperado para o Helix, mas consome recursos em segundo plano."
        )

    if not alerts:
        summary = "O PC parece saudável no momento."
    elif status == "critical":
        summary = "O PC tem pontos críticos que merecem atenção."
    else:
        summary = "O PC está funcional, mas há pontos de atenção."

    return {
        "status": status,
        "summary": summary,
        "alerts": alerts,
        "recommendations": recommendations,
        "storage_summary": storage_summary,
        "running_processes": running_processes,
        "stopped_processes": stopped_processes,
        "raw_metrics": metrics,
    }


def get_system_diagnostic() -> dict:
    metrics = get_system_metrics()
    return analyze_system_health(metrics)