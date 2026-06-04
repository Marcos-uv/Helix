from backend.modules.system.system_metrics import get_system_metrics
from backend.modules.system.storage_scanner import (
    scan_drive_top_level,
    scan_storage_map,
    scan_drive_root_files,
)


def evaluate_storage_audit(
    metrics: dict,
    drive_scan: dict,
    storage_map: dict,
    root_files: dict,
) -> dict:
    alerts = []
    recommendations = []
    safe_candidates = []
    risky_candidates = []

    disk = metrics.get("disk", {})
    storage_devices = metrics.get("storage_devices", [])

    disk_percent = disk.get("percent", 0)
    disk_free_gb = disk.get("free_gb", 0)

    status = "good"
    status_label = "bom"

    if disk_percent >= 90:
        status = "critical"
        status_label = "crítico"
        alerts.append(
            f"O disco principal está crítico: {disk_percent}% usado, apenas {disk_free_gb} GB livres."
        )
        recommendations.append(
            "Prioridade alta: liberar espaço no C:. Idealmente deixar pelo menos 30 a 50 GB livres."
        )
    elif disk_percent >= 80:
        status = "warning"
        status_label = "atenção"
        alerts.append(
            f"O disco principal está com uso alto: {disk_percent}% usado."
        )
        recommendations.append(
            "Recomendado iniciar limpeza preventiva no C:."
        )

    largest_folders = storage_map.get("largest_folders", [])

    for folder in largest_folders:
        path = folder.get("path")
        size_gb = folder.get("size_gb", 0)
        risk = folder.get("risk")
        category = folder.get("category")
        suggestion = folder.get("suggestion")
        stopped_early = folder.get("stopped_early")

        item = {
            "path": path,
            "size_gb": size_gb,
            "risk": risk,
            "category": category,
            "stopped_early": stopped_early,
            "suggestion": suggestion,
        }

        if risk == "high":
            risky_candidates.append(item)
        else:
            safe_candidates.append(item)

        if size_gb >= 2 and risk != "high":
            recommendations.append(
                f"Investigar {path}: ocupa pelo menos {size_gb} GB e parece mais seguro para revisão."
            )

        if risk == "high" and size_gb >= 2:
            recommendations.append(
                f"Não mexer manualmente em {path}. É sensível; use desinstalador, limpeza de disco ou ferramenta oficial."
            )

    root_big_files = root_files.get("files", [])

    for file_item in root_big_files:
        path = file_item.get("path")
        size_gb = file_item.get("size_gb", 0)
        category = file_item.get("category")
        risk = file_item.get("risk")
        suggestion = file_item.get("suggestion")

        if size_gb >= 1:
            alerts.append(f"Arquivo grande encontrado: {path} com {size_gb} GB.")

        if category == "hibernation":
            recommendations.append(
                "Se você não usa hibernação, pode liberar espaço desativando a hibernação pelo Windows. Não apague hiberfil.sys manualmente."
            )

        if category in ["virtual_memory", "system_swap"]:
            recommendations.append(
                f"{path} é arquivo do sistema/memória virtual. Não mexer manualmente."
            )

        item = {
            "path": path,
            "size_gb": size_gb,
            "risk": risk,
            "category": category,
            "suggestion": suggestion,
        }

        if risk == "high":
            risky_candidates.append(item)
        else:
            safe_candidates.append(item)

    storage_summary = []

    for device in storage_devices:
        device_info = {
            "kind": device.get("kind"),
            "name": device.get("name"),
            "bus_type": device.get("bus_type"),
            "health_status": device.get("health_status"),
            "size_gb": device.get("size_gb"),
            "volumes": device.get("volumes", []),
        }

        storage_summary.append(device_info)

        for volume in device.get("volumes", []):
            drive = volume.get("drive_letter")
            used_percent = volume.get("used_percent", 0)
            free_gb = volume.get("free_gb", 0)

            if used_percent >= 90:
                alerts.append(
                    f"Unidade {drive} está quase cheia: {used_percent}% usado, {free_gb} GB livres."
                )

    recommendations = list(dict.fromkeys(recommendations))
    alerts = list(dict.fromkeys(alerts))

    if status == "critical":
        summary = (
            "O C: está em estado crítico de espaço. O scanner encontrou alguns candidatos, "
            "mas a limpeza deve ser feita com cuidado porque várias áreas são sensíveis."
        )
    elif status == "warning":
        summary = (
            "O C: está com uso alto. Ainda não é emergência total, mas vale limpar antes que piore."
        )
    else:
        summary = "O armazenamento parece saudável no momento."

    return {
        "status": status,
        "status_label": status_label,
        "summary": summary,
        "alerts": alerts,
        "recommendations": recommendations,
        "safe_candidates": safe_candidates[:15],
        "risky_candidates": risky_candidates[:15],
        "storage_summary": storage_summary,
    }


def scan_full_storage_audit(
    drive_path: str = "C:/",
    max_depth: int = 2,
    min_size_gb: float = 0.5,
) -> dict:
    metrics = get_system_metrics()

    drive_scan = scan_drive_top_level(
        drive_path=drive_path,
        max_files_per_folder=5000,
    )

    storage_map = scan_storage_map(
        root_path=drive_path,
        max_depth=max_depth,
        max_children_per_folder=30,
        max_files_per_folder=3000,
        min_size_gb=min_size_gb,
    )

    root_files = scan_drive_root_files(
        drive_path=drive_path,
        min_size_gb=0.1,
    )

    evaluation = evaluate_storage_audit(
        metrics=metrics,
        drive_scan=drive_scan,
        storage_map=storage_map,
        root_files=root_files,
    )

    return {
        "mode": "safe_full_storage_audit",
        "message": "Auditoria geral de armazenamento executada.",
        "drive": drive_path,
        "evaluation": evaluation,
        "drive_scan": drive_scan,
        "storage_map": storage_map,
        "root_files": root_files,
        "note": (
            "Alguns tamanhos podem ser aproximados quando stopped_early=true. "
            "Pastas sensíveis como Windows, Program Files e ProgramData devem ser tratadas por ferramentas oficiais."
        ),
    }