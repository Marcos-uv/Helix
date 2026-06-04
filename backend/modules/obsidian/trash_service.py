from datetime import datetime

from backend.modules.obsidian.obsidian_config import (
    OBSIDIAN_VAULT_PATH,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.log_writer import log_event_to_obsidian


def move_note_to_trash(
    relative_path: str,
    reason: str = "Movido para lixeira pelo Helix.",
) -> dict:
    ensure_obsidian_structure()

    source_path = OBSIDIAN_VAULT_PATH / relative_path
    trash_dir = OBSIDIAN_VAULT_PATH / "_Lixeira"

    if not source_path.exists():
        return {
            "moved": False,
            "error": "Nota não encontrada.",
            "source": str(source_path),
        }

    if source_path.suffix.lower() != ".md":
        return {
            "moved": False,
            "error": "Só é permitido mover notas Markdown para a lixeira.",
            "source": str(source_path),
        }

    try:
        source_path.relative_to(OBSIDIAN_VAULT_PATH)
    except ValueError:
        return {
            "moved": False,
            "error": "Caminho fora do vault bloqueado por segurança.",
        }

    trash_dir.mkdir(parents=True, exist_ok=True)

    destination_path = trash_dir / source_path.name

    if destination_path.exists():
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        destination_path = trash_dir / f"{source_path.stem}-{timestamp}{source_path.suffix}"

    source_path.rename(destination_path)

    log_event_to_obsidian(
        event="Nota movida para a lixeira.",
        context="move_note_to_trash",
        details=(
            f"Origem: {relative_path} | "
            f"Destino: {destination_path.relative_to(OBSIDIAN_VAULT_PATH)} | "
            f"Motivo: {reason}"
        ),
    )

    return {
        "moved": True,
        "source": relative_path,
        "destination": str(destination_path.relative_to(OBSIDIAN_VAULT_PATH)),
        "reason": reason,
    }