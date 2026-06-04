from pathlib import Path
import heapq
import time

from backend.modules.system.formatters import bytes_to_gb
from backend.modules.system.storage_scanner import (
    is_reparse_point,
    safe_is_file,
)
from backend.modules.system.storage_classifier import classify_path_for_cleanup


def scan_full_drive_exhaustive(
    root_path: str = "C:/",
    top_limit: int = 50,
) -> dict:
    root = Path(root_path)

    if not root.exists():
        return {
            "mode": "full_exhaustive_scan",
            "error": f"Caminho não encontrado: {root_path}",
        }

    start_time = time.time()

    total_bytes = 0
    file_count = 0
    folder_count = 0
    skipped_count = 0
    permission_errors = []

    largest_files_heap = []
    largest_folders_heap = []

    def add_to_heap(heap: list, item: tuple):
        heapq.heappush(heap, item)

        if len(heap) > top_limit:
            heapq.heappop(heap)

    def scan_folder(folder: Path) -> int:
        nonlocal total_bytes
        nonlocal file_count
        nonlocal folder_count
        nonlocal skipped_count

        folder_count += 1
        folder_total = 0

        try:
            children = list(folder.iterdir())
        except (OSError, PermissionError) as exc:
            skipped_count += 1

            if len(permission_errors) < 100:
                permission_errors.append(
                    {
                        "path": str(folder),
                        "error": str(exc),
                    }
                )

            return 0

        for child in children:
            try:
                if is_reparse_point(child):
                    skipped_count += 1
                    continue

                if safe_is_file(child):
                    size = child.stat().st_size
                    total_bytes += size
                    folder_total += size
                    file_count += 1

                    add_to_heap(
                        largest_files_heap,
                        (size, str(child)),
                    )

                elif child.is_dir():
                    child_total = scan_folder(child)
                    folder_total += child_total

            except (OSError, PermissionError) as exc:
                skipped_count += 1

                if len(permission_errors) < 100:
                    permission_errors.append(
                        {
                            "path": str(child),
                            "error": str(exc),
                        }
                    )

        add_to_heap(
            largest_folders_heap,
            (folder_total, str(folder)),
        )

        return folder_total

    scan_folder(root)

    largest_files = []

    for size, path in sorted(largest_files_heap, reverse=True):
        size_gb = bytes_to_gb(size)
        classification = classify_path_for_cleanup(Path(path), size_gb)

        largest_files.append(
            {
                "path": path,
                "size_gb": size_gb,
                **classification,
            }
        )

    largest_folders = []

    for size, path in sorted(largest_folders_heap, reverse=True):
        size_gb = bytes_to_gb(size)
        classification = classify_path_for_cleanup(Path(path), size_gb)

        largest_folders.append(
            {
                "path": path,
                "size_gb": size_gb,
                **classification,
            }
        )

    safe_candidates = []
    risky_candidates = []

    for item in largest_folders + largest_files:
        if item.get("risk") == "high":
            risky_candidates.append(item)
        else:
            safe_candidates.append(item)

    alerts = []
    recommendations = []

    if total_bytes > 0:
        alerts.append(
            f"Foram encontrados {bytes_to_gb(total_bytes)} GB acessíveis durante a varredura."
        )

    for item in largest_folders[:15]:
        if item.get("risk") == "high":
            recommendations.append(
                f"Não mexer manualmente em {item['path']}. Motivo: {item['suggestion']}"
            )
        elif item.get("size_gb", 0) >= 1:
            recommendations.append(
                f"Investigar {item['path']}: ocupa {item['size_gb']} GB e pode ter potencial de limpeza/migração."
            )

    for item in largest_files[:15]:
        if item.get("risk") == "high":
            recommendations.append(
                f"Não mexer manualmente em {item['path']}. Motivo: {item['suggestion']}"
            )
        elif item.get("size_gb", 0) >= 1:
            recommendations.append(
                f"Arquivo grande para revisar: {item['path']} ocupa {item['size_gb']} GB."
            )

    return {
        "mode": "full_exhaustive_scan",
        "message": "Varredura completa executada.",
        "root": str(root),
        "elapsed_seconds": round(time.time() - start_time, 2),
        "total_scanned_gb": bytes_to_gb(total_bytes),
        "file_count": file_count,
        "folder_count": folder_count,
        "skipped_count": skipped_count,
        "permission_errors_sample": permission_errors,
        "largest_folders": largest_folders,
        "largest_files": largest_files,
        "safe_candidates": safe_candidates[:top_limit],
        "risky_candidates": risky_candidates[:top_limit],
        "alerts": list(dict.fromkeys(alerts)),
        "recommendations": list(dict.fromkeys(recommendations)),
        "note": (
            "Este scanner tenta ler tudo que estiver acessível. "
            "Itens sem permissão, junctions, symlinks e reparse points são ignorados."
        ),
    }


def scan_specific_folder_audit(
    folder_path: str,
    top_limit: int = 30,
) -> dict:
    root = Path(folder_path)

    if not root.exists():
        return {
            "mode": "specific_folder_audit",
            "found": False,
            "error": f"Pasta não encontrada: {folder_path}",
        }

    if not root.is_dir():
        return {
            "mode": "specific_folder_audit",
            "found": False,
            "error": f"O caminho informado não é uma pasta: {folder_path}",
        }

    start_time = time.time()

    total_bytes = 0
    file_count = 0
    folder_count = 0
    skipped_count = 0
    permission_errors = []

    largest_files_heap = []
    largest_folders_heap = []

    def add_to_heap(heap: list, item: tuple):
        heapq.heappush(heap, item)

        if len(heap) > top_limit:
            heapq.heappop(heap)

    def scan_folder(folder: Path) -> int:
        nonlocal total_bytes
        nonlocal file_count
        nonlocal folder_count
        nonlocal skipped_count

        folder_count += 1
        folder_total = 0

        try:
            children = list(folder.iterdir())
        except (OSError, PermissionError) as exc:
            skipped_count += 1

            if len(permission_errors) < 100:
                permission_errors.append(
                    {
                        "path": str(folder),
                        "error": str(exc),
                    }
                )

            return 0

        for child in children:
            try:
                if is_reparse_point(child):
                    skipped_count += 1
                    continue

                if safe_is_file(child):
                    size = child.stat().st_size
                    total_bytes += size
                    folder_total += size
                    file_count += 1

                    add_to_heap(
                        largest_files_heap,
                        (size, str(child)),
                    )

                elif child.is_dir():
                    child_total = scan_folder(child)
                    folder_total += child_total

            except (OSError, PermissionError) as exc:
                skipped_count += 1

                if len(permission_errors) < 100:
                    permission_errors.append(
                        {
                            "path": str(child),
                            "error": str(exc),
                        }
                    )

        add_to_heap(
            largest_folders_heap,
            (folder_total, str(folder)),
        )

        return folder_total

    scan_folder(root)

    total_gb = bytes_to_gb(total_bytes)
    root_classification = classify_path_for_cleanup(root, total_gb)

    largest_files = []

    for size, path in sorted(largest_files_heap, reverse=True):
        size_gb = bytes_to_gb(size)
        classification = classify_path_for_cleanup(Path(path), size_gb)

        largest_files.append(
            {
                "path": path,
                "size_gb": size_gb,
                **classification,
            }
        )

    largest_folders = []

    for size, path in sorted(largest_folders_heap, reverse=True):
        size_gb = bytes_to_gb(size)
        classification = classify_path_for_cleanup(Path(path), size_gb)

        largest_folders.append(
            {
                "path": path,
                "size_gb": size_gb,
                **classification,
            }
        )

    safe_candidates = []
    risky_candidates = []

    for item in largest_folders + largest_files:
        if item.get("risk") == "high":
            risky_candidates.append(item)
        else:
            safe_candidates.append(item)

    alerts = []
    recommendations = []

    if total_gb > 0:
        alerts.append(f"A pasta analisada ocupa aproximadamente {total_gb} GB acessíveis.")

    for item in largest_folders[:10]:
        if item.get("risk") == "high":
            recommendations.append(
                f"Não mexer manualmente em {item['path']}. Motivo: {item['suggestion']}"
            )
        elif item.get("size_gb", 0) >= 0.5:
            recommendations.append(
                f"Investigar {item['path']}: ocupa {item['size_gb']} GB."
            )

    for item in largest_files[:10]:
        if item.get("risk") == "high":
            recommendations.append(
                f"Não mexer manualmente em {item['path']}. Motivo: {item['suggestion']}"
            )
        elif item.get("size_gb", 0) >= 0.5:
            recommendations.append(
                f"Arquivo grande para revisar: {item['path']} ocupa {item['size_gb']} GB."
            )

    if root_classification.get("risk") == "high":
        summary = (
            "A pasta analisada parece sensível. O Helix conseguiu mapear o conteúdo, "
            "mas qualquer limpeza deve ser feita com muito cuidado."
        )
    elif total_gb >= 10:
        summary = (
            "A pasta analisada é grande e pode ter potencial de limpeza ou migração."
        )
    else:
        summary = (
            "A pasta analisada não parece extremamente pesada, mas o relatório mostra os maiores itens internos."
        )

    return {
        "mode": "specific_folder_audit",
        "found": True,
        "message": "Auditoria de pasta específica executada.",
        "path": str(root),
        "elapsed_seconds": round(time.time() - start_time, 2),
        "total_size_gb": total_gb,
        "file_count": file_count,
        "folder_count": folder_count,
        "skipped_count": skipped_count,
        "root_risk": root_classification.get("risk"),
        "root_category": root_classification.get("category"),
        "summary": summary,
        "alerts": list(dict.fromkeys(alerts)),
        "recommendations": list(dict.fromkeys(recommendations)),
        "largest_folders": largest_folders,
        "largest_files": largest_files,
        "safe_candidates": safe_candidates[:top_limit],
        "risky_candidates": risky_candidates[:top_limit],
        "permission_errors_sample": permission_errors,
        "note": (
            "Este scanner analisa apenas a pasta informada. "
            "Itens sem permissão, junctions, symlinks e reparse points são ignorados."
        ),
    }