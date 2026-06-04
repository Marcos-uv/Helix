from pathlib import Path


def classify_storage_folder(name: str, path: Path, size_gb: float) -> dict:
    path_text = str(path).lower()

    if "windows" in path_text or "program files" in path_text:
        return {
            "risk": "high",
            "category": "system",
            "suggestion": "Não apagar manualmente. Pasta de sistema ou programas.",
        }

    if "temp" in path_text:
        return {
            "risk": "medium",
            "category": "cache",
            "suggestion": "Pode conter arquivos temporários, mas revisar antes de limpar.",
        }

    if name.lower() in ["downloads", "desktop", "vídeos", "videos", "pictures", "imagens"]:
        return {
            "risk": "low",
            "category": "user_files",
            "suggestion": "Boa candidata para revisão manual, mover ou apagar arquivos antigos.",
        }

    if size_gb >= 10:
        return {
            "risk": "medium",
            "category": "large_folder",
            "suggestion": "Pasta grande. Revisar conteúdo antes de qualquer ação.",
        }

    return {
        "risk": "low",
        "category": "general",
        "suggestion": "Sem alerta forte. Revisar apenas se precisar liberar espaço.",
    }


def classify_drive_root_folder(name: str, path: Path, size_gb: float) -> dict:
    name_lower = name.lower()

    if name_lower in ["windows", "$windows.~bt", "$winreagent"]:
        return {
            "risk": "high",
            "category": "system",
            "suggestion": "Pasta de sistema. Não apagar manualmente.",
        }

    if name_lower in ["program files", "program files (x86)"]:
        return {
            "risk": "high",
            "category": "programs",
            "suggestion": "Contém programas instalados. Desinstale pelo Windows, não apague a pasta manualmente.",
        }

    if name_lower in ["programdata"]:
        return {
            "risk": "high",
            "category": "program_data",
            "suggestion": "Contém dados de programas. Revisar com cuidado; não apagar manualmente.",
        }

    if name_lower in ["users", "usuários", "usuarios"]:
        return {
            "risk": "medium",
            "category": "user_data",
            "suggestion": "Provável local de arquivos pessoais, AppData, caches e projetos. Bom candidato para análise detalhada.",
        }

    if name_lower in ["temp", "tmp"]:
        return {
            "risk": "medium",
            "category": "cache",
            "suggestion": "Pode conter temporários. Revisar antes de limpar.",
        }

    if size_gb >= 10:
        return {
            "risk": "medium",
            "category": "large_folder",
            "suggestion": "Pasta grande. Investigar antes de qualquer ação.",
        }

    return {
        "risk": "low",
        "category": "general",
        "suggestion": "Sem alerta forte. Revisar apenas se necessário.",
    }


def classify_any_folder(path: Path, size_gb: float) -> dict:
    path_text = str(path).lower()
    name = path.name.lower()

    if "\\windows" in path_text or "/windows" in path_text:
        return {
            "risk": "high",
            "category": "system",
            "suggestion": "Pasta de sistema. Não apagar manualmente. Use ferramentas do Windows.",
        }

    if "program files" in path_text:
        return {
            "risk": "high",
            "category": "programs",
            "suggestion": "Contém programas instalados. Use o desinstalador do Windows.",
        }

    if "programdata" in path_text:
        return {
            "risk": "high",
            "category": "program_data",
            "suggestion": "Dados de programas. Revisar com muito cuidado.",
        }

    if "appdata" in path_text:
        return {
            "risk": "medium",
            "category": "app_cache",
            "suggestion": "Pode conter cache e dados de aplicativos. Investigar antes de apagar.",
        }

    if name in ["downloads", "desktop", "videos", "vídeos", "pictures", "imagens"]:
        return {
            "risk": "low",
            "category": "user_files",
            "suggestion": "Boa candidata para revisão manual ou mover arquivos para D: ou E:.",
        }

    if "temp" in path_text or "cache" in path_text:
        return {
            "risk": "medium",
            "category": "cache",
            "suggestion": "Pode conter temporários/cache. Revisar antes de limpar.",
        }

    if size_gb >= 10:
        return {
            "risk": "medium",
            "category": "large_folder",
            "suggestion": "Pasta grande. Investigar conteúdo antes de qualquer ação.",
        }

    return {
        "risk": "low",
        "category": "general",
        "suggestion": "Sem alerta forte. Revisar apenas se necessário.",
    }


def classify_root_file(path: Path, size_gb: float) -> dict:
    name = path.name.lower()

    if name == "pagefile.sys":
        return {
            "risk": "high",
            "category": "virtual_memory",
            "suggestion": (
                "Arquivo de memória virtual do Windows. Não apagar manualmente. "
                "Pode ser ajustado pelas configurações avançadas do sistema."
            ),
        }

    if name == "hiberfil.sys":
        return {
            "risk": "medium",
            "category": "hibernation",
            "suggestion": (
                "Arquivo de hibernação do Windows. Pode ser removido desativando a hibernação "
                "com comando apropriado, mas não apague manualmente."
            ),
        }

    if name == "swapfile.sys":
        return {
            "risk": "high",
            "category": "system_swap",
            "suggestion": "Arquivo de swap do Windows. Não apagar manualmente.",
        }

    if path.suffix.lower() in [".log", ".tmp", ".bak", ".old"]:
        return {
            "risk": "medium",
            "category": "temporary_or_backup",
            "suggestion": "Pode ser temporário ou backup. Revisar origem antes de apagar.",
        }

    if size_gb >= 1:
        return {
            "risk": "medium",
            "category": "large_file",
            "suggestion": "Arquivo grande na raiz do disco. Investigar antes de qualquer ação.",
        }

    return {
        "risk": "low",
        "category": "general",
        "suggestion": "Arquivo comum. Sem alerta forte.",
    }


def classify_path_for_cleanup(path: Path, size_gb: float) -> dict:
    path_text = str(path).lower()
    name = path.name.lower()

    if "\\windows" in path_text or "/windows" in path_text:
        return {
            "risk": "high",
            "category": "system",
            "suggestion": "Área do Windows. Use Limpeza de Disco ou Configurações do Windows.",
        }

    if "program files" in path_text:
        return {
            "risk": "high",
            "category": "installed_programs",
            "suggestion": "Programa instalado. Remova pelo desinstalador do Windows.",
        }

    if "programdata" in path_text:
        return {
            "risk": "high",
            "category": "program_data",
            "suggestion": "Dados de programas. Revisar com muito cuidado.",
        }

    if "postgres" in path_text or "postgresql" in path_text:
        return {
            "risk": "high",
            "category": "database",
            "suggestion": "Pode conter dados do PostgreSQL. Não mexer sem backup e confirmação.",
        }

    if "appdata" in path_text:
        return {
            "risk": "medium",
            "category": "appdata",
            "suggestion": "Pode conter cache e dados de aplicativos. Investigar subpastas antes de limpar.",
        }

    if "$recycle.bin" in path_text:
        return {
            "risk": "low",
            "category": "recycle_bin",
            "suggestion": "Lixeira do Windows. Pode liberar espaço ao esvaziar, se você tiver certeza.",
        }

    if "temp" in path_text or "cache" in path_text:
        return {
            "risk": "medium",
            "category": "cache_or_temp",
            "suggestion": "Pode conter temporários/cache. Revisar antes de limpar.",
        }

    if name in [
        "downloads",
        "desktop",
        "videos",
        "vídeos",
        "pictures",
        "imagens",
        "documents",
        "documentos",
    ]:
        return {
            "risk": "low",
            "category": "user_files",
            "suggestion": "Boa candidata para revisão manual, mover para outro disco ou apagar arquivos antigos.",
        }

    if size_gb >= 5:
        return {
            "risk": "medium",
            "category": "large_item",
            "suggestion": "Item grande. Investigar antes de qualquer ação.",
        }

    return {
        "risk": "low",
        "category": "general",
        "suggestion": "Sem alerta forte. Revisar apenas se necessário.",
    }