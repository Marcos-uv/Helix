from backend.modules.obsidian.obsidian_config import (
    OBSIDIAN_VAULT_PATH,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.file_utils import read_text_file


def is_inside_managed_folder(note_path) -> bool:
    try:
        relative = note_path.relative_to(OBSIDIAN_VAULT_PATH)
    except ValueError:
        return True

    parts = relative.parts

    if not parts:
        return True

    managed_roots = {
        "Helix Brain",
        "Helix Logs",
        "_Lixeira",
    }

    return parts[0] in managed_roots


def suggest_note_destination(title: str, content: str) -> dict:
    text = f"{title} {content}".lower()

    if any(
        term in text
        for term in [
            "autenticação",
            "autenticacao",
            "usuário",
            "usuario",
            "login",
            "multi-usuário",
            "multiusuario",
        ]
    ):
        return {
            "folder": "Helix Brain/Arquitetura",
            "category": "architecture",
            "reason": "Parece tratar de autenticação, usuários ou estrutura do sistema.",
        }

    if any(
        term in text
        for term in [
            "cache",
            "performance",
            "otimização",
            "otimizacao",
        ]
    ):
        return {
            "folder": "Helix Brain/Arquitetura",
            "category": "architecture",
            "reason": "Parece tratar de arquitetura, performance ou otimização.",
        }

    if any(
        term in text
        for term in [
            "frontend",
            "interface",
            "visual",
            "orb",
            "tela",
            "dashboard",
        ]
    ):
        return {
            "folder": "Helix Brain/Ideias",
            "category": "idea",
            "reason": "Parece ser uma ideia ou melhoria visual/frontend.",
        }

    if any(
        term in text
        for term in [
            "plugin",
            "extensão",
            "extensao",
            "módulo",
            "modulo",
        ]
    ):
        return {
            "folder": "Helix Brain/Arquitetura",
            "category": "architecture",
            "reason": "Parece tratar de módulos, plugins ou extensões do Helix.",
        }

    if any(
        term in text
        for term in [
            "memória",
            "memoria",
            "rag",
            "rede neural",
            "neurônio",
            "neuronio",
            "obsidian",
            "postgres",
        ]
    ):
        return {
            "folder": "Helix Brain/Memorias",
            "category": "memory",
            "reason": "Parece tratar de memória, RAG, Obsidian ou banco de dados.",
        }

    if any(
        term in text
        for term in [
            "regra",
            "segurança",
            "seguranca",
            "permissão",
            "permissao",
            "confirmar",
            "apagar",
        ]
    ):
        return {
            "folder": "Helix Brain/Regras",
            "category": "system_rule",
            "reason": "Parece conter regra de comportamento ou segurança.",
        }

    return {
        "folder": "Helix Brain/Ideias",
        "category": "idea",
        "reason": "Não foi possível classificar com alta precisão; sugerido como ideia geral.",
    }


def scan_loose_obsidian_notes(limit: int = 50) -> dict:
    ensure_obsidian_structure()

    loose_notes = []

    for note_path in OBSIDIAN_VAULT_PATH.glob("*.md"):
        if is_inside_managed_folder(note_path):
            continue

        content = read_text_file(note_path, max_chars=1200)
        suggestion = suggest_note_destination(note_path.stem, content)

        loose_notes.append(
            {
                "title": note_path.stem,
                "path": str(note_path.relative_to(OBSIDIAN_VAULT_PATH)),
                "suggested_folder": suggestion["folder"],
                "category": suggestion["category"],
                "reason": suggestion["reason"],
                "preview": content[:300].strip(),
            }
        )

        if len(loose_notes) >= limit:
            break

    return {
        "count": len(loose_notes),
        "notes": loose_notes,
    }


def move_obsidian_note(
    relative_path: str,
    destination_folder: str,
) -> dict:
    ensure_obsidian_structure()

    source_path = OBSIDIAN_VAULT_PATH / relative_path
    destination_dir = OBSIDIAN_VAULT_PATH / destination_folder

    if not source_path.exists():
        return {
            "moved": False,
            "error": "Nota de origem não encontrada.",
            "source": str(source_path),
        }

    if source_path.suffix.lower() != ".md":
        return {
            "moved": False,
            "error": "Só é permitido mover arquivos Markdown.",
            "source": str(source_path),
        }

    try:
        source_path.relative_to(OBSIDIAN_VAULT_PATH)
    except ValueError:
        return {
            "moved": False,
            "error": "Caminho fora do vault bloqueado por segurança.",
        }

    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = destination_dir / source_path.name

    if destination_path.exists():
        return {
            "moved": False,
            "error": "Já existe uma nota com esse nome no destino.",
            "source": str(source_path.relative_to(OBSIDIAN_VAULT_PATH)),
            "destination": str(destination_path.relative_to(OBSIDIAN_VAULT_PATH)),
        }

    source_path.rename(destination_path)

    return {
        "moved": True,
        "source": str(source_path.relative_to(OBSIDIAN_VAULT_PATH)),
        "destination": str(destination_path.relative_to(OBSIDIAN_VAULT_PATH)),
    }