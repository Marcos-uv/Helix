from pathlib import Path
import time

from backend.modules.system.formatters import bytes_to_gb
from backend.modules.system.storage_classifier import (
    classify_storage_folder,
    classify_drive_root_folder,
    classify_any_folder,
    classify_root_file,
)


def is_reparse_point(path: Path) -> bool:
    try:
        return path.is_symlink() or bool(path.stat().st_file_attributes & 0x400)
    except Exception:
        return False


def safe_is_dir(path: Path) -> bool:
    try:
        return path.is_dir()
    except (OSError, PermissionError):
        return False


def safe_is_file(path: Path) -> bool:
    try:
        return path.is_file()
    except (OSError, PermissionError):
        return False


def get_folder_size(
    path: Path,
    max_files: int = 5000,
    max_seconds: float = 2.5,
) -> dict:
    total_size = 0
    file_count = 0
    skipped = 0
    stopped_early = False
    start_time = time.time()

    if not path.exists():
        return {
            "exists": False,
            "size_gb": 0,
            "file_count": 0,
            "skipped": 0,
            "stopped_early": False,
            "error": "Pasta não encontrada.",
        }

    try:
        for item in path.rglob("*"):
            if file_count >= max_files:
                stopped_early = True
                break

            if time.time() - start_time >= max_seconds:
                stopped_early = True
                break

            try:
                if is_reparse_point(item):
                    skipped += 1
                    continue

                if item.is_file():
                    total_size += item.stat().st_size
                    file_count += 1

            except (OSError, PermissionError):
                skipped += 1

        return {
            "exists": True,
            "size_gb": bytes_to_gb(total_size),
            "file_count": file_count,
            "skipped": skipped,
            "stopped_early": stopped_early,
            "error": None,
        }

    except (OSError, PermissionError) as exc:
        return {
            "exists": True,
            "size_gb": bytes_to_gb(total_size),
            "file_count": file_count,
            "skipped": skipped,
            "stopped_early": stopped_early,
            "error": str(exc),
        }


def scan_storage_usage() -> dict:
    user_profile = Path.home()

    folders_to_scan = [
        {"name": "Downloads", "path": user_profile / "Downloads"},
        {"name": "Desktop", "path": user_profile / "Desktop"},
        {"name": "Documents", "path": user_profile / "Documents"},
        {"name": "Pictures", "path": user_profile / "Pictures"},
        {"name": "Videos", "path": user_profile / "Videos"},
        {"name": "User Temp", "path": user_profile / "AppData" / "Local" / "Temp"},
        {"name": "Windows Temp", "path": Path("C:/Windows/Temp")},
    ]

    results = []

    for folder in folders_to_scan:
        path = folder["path"]
        size_info = get_folder_size(path)

        classification = classify_storage_folder(
            name=folder["name"],
            path=path,
            size_gb=size_info["size_gb"],
        )

        results.append(
            {
                "name": folder["name"],
                "path": str(path),
                **size_info,
                **classification,
            }
        )

    results.sort(key=lambda item: item["size_gb"], reverse=True)

    total_scanned_gb = round(
        sum(item["size_gb"] for item in results if item["exists"]),
        2,
    )

    alerts = []
    recommendations = []

    for item in results:
        if not item["exists"]:
            continue

        if item["size_gb"] >= 10:
            alerts.append(f"{item['name']} está grande: {item['size_gb']} GB.")

        if item["category"] == "user_files" and item["size_gb"] >= 5:
            recommendations.append(
                f"Revisar {item['name']}: pode ter arquivos antigos para mover para D: ou E:."
            )

        if item["category"] == "cache" and item["size_gb"] >= 3:
            recommendations.append(
                f"Revisar {item['name']}: pode conter temporários acumulados."
            )

    return {
        "mode": "safe_scan_only",
        "message": "Scanner de armazenamento executado.",
        "total_scanned_gb": total_scanned_gb,
        "folders": results,
        "alerts": alerts,
        "recommendations": recommendations,
    }


def scan_drive_top_level(
    drive_path: str = "C:/",
    max_files_per_folder: int = 5000,
) -> dict:
    drive = Path(drive_path)

    if not drive.exists():
        return {
            "mode": "safe_scan_only",
            "error": f"Unidade não encontrada: {drive_path}",
            "folders": [],
        }

    results = []

    try:
        items = [
            item for item in drive.iterdir()
            if item.is_dir() and not is_reparse_point(item)
        ]
    except (OSError, PermissionError) as exc:
        return {
            "mode": "safe_scan_only",
            "error": str(exc),
            "folders": [],
        }

    for folder in items:
        size_info = get_folder_size(
            folder,
            max_files=max_files_per_folder,
            max_seconds=2.5,
        )

        classification = classify_drive_root_folder(
            name=folder.name,
            path=folder,
            size_gb=size_info.get("size_gb", 0),
        )

        results.append(
            {
                "name": folder.name,
                "path": str(folder),
                **size_info,
                **classification,
            }
        )

    results.sort(key=lambda item: item.get("size_gb", 0), reverse=True)

    alerts = []
    recommendations = []

    for item in results:
        size_gb = item.get("size_gb", 0)

        if item.get("stopped_early"):
            recommendations.append(
                f"{item['path']} é grande demais para escanear completamente agora. Resultado aproximado."
            )

        if size_gb >= 20:
            alerts.append(
                f"{item['path']} ocupou pelo menos {size_gb} GB dentro do limite analisado."
            )

        if item.get("category") == "user_data":
            recommendations.append(
                f"Investigar {item['path']}. Geralmente é onde ficam AppData, OneDrive, Downloads e projetos."
            )

        if item.get("category") == "programs":
            recommendations.append(
                f"Revisar programas instalados em {item['path']} pelo desinstalador do Windows."
            )

        if item.get("category") == "system":
            recommendations.append(
                f"Evitar mexer manualmente em {item['path']}. Use ferramentas do Windows se precisar limpar."
            )

    return {
        "mode": "safe_scan_only",
        "message": "Scanner da raiz do disco executado.",
        "drive": str(drive),
        "folders": results,
        "alerts": alerts,
        "recommendations": recommendations,
        "total_scanned_gb": round(
            sum(item.get("size_gb", 0) for item in results if item.get("exists")),
            2,
        ),
        "note": "Os tamanhos podem ser aproximados quando stopped_early=true.",
    }


def scan_storage_map(
    root_path: str = "C:/",
    max_depth: int = 2,
    max_children_per_folder: int = 30,
    max_files_per_folder: int = 3000,
    min_size_gb: float = 0.5,
) -> dict:
    root = Path(root_path)

    if not root.exists():
        return {
            "mode": "safe_general_scan",
            "error": f"Caminho não encontrado: {root_path}",
            "folders": [],
        }

    found_folders = []

    def scan_level(current_path: Path, depth: int):
        if depth > max_depth:
            return

        try:
            children = [
                item for item in current_path.iterdir()
                if item.is_dir() and not is_reparse_point(item)
            ]
        except (OSError, PermissionError):
            return

        children = children[:max_children_per_folder]

        for child in children:
            size_info = get_folder_size(
                child,
                max_files=max_files_per_folder,
                max_seconds=1.5,
            )

            size_gb = size_info.get("size_gb", 0)

            if size_gb >= min_size_gb or size_info.get("stopped_early"):
                classification = classify_any_folder(child, size_gb)

                found_folders.append(
                    {
                        "name": child.name,
                        "path": str(child),
                        "depth": depth,
                        **size_info,
                        **classification,
                    }
                )

            path_text = str(child).lower()
            blocked_deep_scan = (
                "\\windows" in path_text
                or "/windows" in path_text
                or "program files" in path_text
            )

            if not blocked_deep_scan:
                scan_level(child, depth + 1)

    scan_level(root, 1)

    found_folders.sort(
        key=lambda item: (
            item.get("size_gb", 0),
            1 if item.get("stopped_early") else 0,
        ),
        reverse=True,
    )

    alerts = []
    recommendations = []

    for item in found_folders[:20]:
        size_gb = item.get("size_gb", 0)
        path = item.get("path")

        if item.get("stopped_early"):
            recommendations.append(
                f"{path} parece grande, mas foi interrompida por limite de tempo. Resultado aproximado."
            )

        if size_gb >= 5:
            alerts.append(f"{path} ocupa pelo menos {size_gb} GB.")

        if item.get("risk") == "low" and size_gb >= 1:
            recommendations.append(
                f"{path} parece mais segura para revisão manual ou mover arquivos."
            )

        if item.get("risk") == "high":
            recommendations.append(
                f"{path} é sensível. Evite mexer manualmente."
            )

    return {
        "mode": "safe_general_scan",
        "message": "Scanner geral executado.",
        "root": str(root),
        "max_depth": max_depth,
        "min_size_gb": min_size_gb,
        "folders_found": len(found_folders),
        "largest_folders": found_folders[:30],
        "alerts": alerts,
        "recommendations": recommendations,
        "note": "Os tamanhos podem ser aproximados quando stopped_early=true.",
    }


def scan_drive_root_files(
    drive_path: str = "C:/",
    min_size_gb: float = 0.1,
) -> dict:
    drive = Path(drive_path)

    if not drive.exists():
        return {
            "mode": "safe_scan_only",
            "error": f"Unidade não encontrada: {drive_path}",
            "files": [],
        }

    files = []

    try:
        items = [item for item in drive.iterdir() if item.is_file()]
    except (OSError, PermissionError) as exc:
        return {
            "mode": "safe_scan_only",
            "error": str(exc),
            "files": [],
        }

    for file_path in items:
        try:
            size_bytes = file_path.stat().st_size
            size_gb = bytes_to_gb(size_bytes)
        except (OSError, PermissionError):
            continue

        if size_gb < min_size_gb:
            continue

        classification = classify_root_file(file_path, size_gb)

        files.append(
            {
                "name": file_path.name,
                "path": str(file_path),
                "size_gb": size_gb,
                **classification,
            }
        )

    files.sort(key=lambda item: item.get("size_gb", 0), reverse=True)

    alerts = []
    recommendations = []

    for item in files:
        path = item.get("path")
        size_gb = item.get("size_gb")
        category = item.get("category")

        if size_gb >= 1:
            alerts.append(f"{path} ocupa {size_gb} GB.")

        if category == "hibernation":
            recommendations.append(
                "Se você não usa hibernação, pode liberar espaço desativando a hibernação pelo Windows."
            )

        if category == "virtual_memory":
            recommendations.append(
                "O pagefile.sys pode ser grande. Ajuste apenas pelas configurações do Windows se necessário."
            )

        if category in ["system_swap", "virtual_memory"]:
            recommendations.append(f"Não mexer manualmente em {path}.")

    return {
        "mode": "safe_scan_only",
        "message": "Scanner de arquivos grandes da raiz executado.",
        "drive": str(drive),
        "min_size_gb": min_size_gb,
        "files_found": len(files),
        "files": files,
        "alerts": alerts,
        "recommendations": recommendations,
    }