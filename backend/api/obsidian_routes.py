from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.modules.obsidian.obsidian_config import (
    OBSIDIAN_VAULT_PATH,
    HELIX_BRAIN_DIR,
    HELIX_LOGS_DIR,
    BRAIN_FOLDERS,
    LOGS_FOLDERS,
    ensure_obsidian_structure,
)

from backend.modules.obsidian.log_writer import log_event_to_obsidian

from backend.modules.obsidian.note_search import (
    search_obsidian_notes,
    read_obsidian_note_by_path,
)

from backend.modules.obsidian.note_organizer import (
    scan_loose_obsidian_notes,
    move_obsidian_note,
)

from backend.modules.obsidian.duplicate_finder import (
    find_possible_duplicate_notes,
)

from backend.modules.obsidian.trash_service import move_note_to_trash

def require_obsidian():
    from backend.core.settings import get_settings
    if not get_settings().obsidian_enabled:
        raise HTTPException(409, "A integração com o Obsidian está pausada.")


router = APIRouter(dependencies=[Depends(require_obsidian)])


class OrganizeNoteRequest(BaseModel):
    path: str
    destination_folder: str


class TrashNoteRequest(BaseModel):
    path: str
    confirm: bool = False
    reason: str = "Possível duplicata confirmada pelo usuário."


@router.get("/obsidian/status")
def obsidian_status():
    try:
        ensure_obsidian_structure()

        brain_folders_status = {}

        for folder_name, folder_path in BRAIN_FOLDERS.items():
            brain_folders_status[folder_name] = {
                "path": str(folder_path),
                "exists": folder_path.exists(),
                "notes_count": (
                    len(list(folder_path.glob("*.md")))
                    if folder_path.exists()
                    else 0
                ),
            }

        logs_folders_status = {}

        for folder_name, folder_path in LOGS_FOLDERS.items():
            logs_folders_status[folder_name] = {
                "path": str(folder_path),
                "exists": folder_path.exists(),
                "notes_count": (
                    len(list(folder_path.glob("*.md")))
                    if folder_path.exists()
                    else 0
                ),
            }

        brain_root_notes = (
            len(list(HELIX_BRAIN_DIR.glob("*.md")))
            if HELIX_BRAIN_DIR.exists()
            else 0
        )

        logs_root_notes = (
            len(list(HELIX_LOGS_DIR.glob("*.md")))
            if HELIX_LOGS_DIR.exists()
            else 0
        )

        try:
            log_event_to_obsidian(
                event="Status do Obsidian consultado.",
                context="/obsidian/status",
                details="O Helix verificou a estrutura do vault.",
            )
        except Exception as log_exc:
            print(f"Erro ao registrar evento no Obsidian: {log_exc}")

        return {
            "vault_path": str(OBSIDIAN_VAULT_PATH),
            "vault_exists": OBSIDIAN_VAULT_PATH.exists(),
            "helix_brain_exists": HELIX_BRAIN_DIR.exists(),
            "helix_logs_exists": HELIX_LOGS_DIR.exists(),
            "brain_root_notes": brain_root_notes,
            "logs_root_notes": logs_root_notes,
            "brain_folders": brain_folders_status,
            "logs_folders": logs_folders_status,
        }

    except Exception as e:
        return {
            "error": str(e),
            "vault_path": str(OBSIDIAN_VAULT_PATH),
        }


@router.get("/obsidian/search")
def obsidian_search(query: str, limit: int = 10, scope: str = "brain"):
    try:
        results = search_obsidian_notes(
            query=query,
            limit=limit,
            scope=scope,
        )

        return {
            "query": query,
            "scope": scope,
            "count": len(results),
            "results": results,
        }

    except Exception as e:
        return {
            "error": str(e),
            "query": query,
            "scope": scope,
        }


@router.get("/obsidian/read")
def obsidian_read(path: str):
    try:
        return read_obsidian_note_by_path(path)

    except Exception as e:
        return {
            "found": False,
            "error": str(e),
            "path": path,
        }


@router.get("/obsidian/scan-loose")
def obsidian_scan_loose(limit: int = 50):
    try:
        result = scan_loose_obsidian_notes(limit=limit)

        try:
            log_event_to_obsidian(
                event="Scanner de notas soltas executado.",
                context="/obsidian/scan-loose",
                details=f"Notas encontradas: {result['count']}",
            )
        except Exception as log_exc:
            print(f"Erro ao registrar evento do scanner: {log_exc}")

        return result

    except Exception as e:
        return {
            "error": str(e),
        }


@router.post("/obsidian/organize-note")
def obsidian_organize_note(request: OrganizeNoteRequest):
    try:
        result = move_obsidian_note(
            relative_path=request.path,
            destination_folder=request.destination_folder,
        )

        try:
            log_event_to_obsidian(
                event="Nota organizada no Obsidian.",
                context="/obsidian/organize-note",
                details=(
                    f"Origem: {request.path} | "
                    f"Destino: {request.destination_folder} | "
                    f"Movida: {result.get('moved')}"
                ),
            )
        except Exception as log_exc:
            print(f"Erro ao registrar evento de organização: {log_exc}")

        return result

    except Exception as e:
        return {
            "moved": False,
            "error": str(e),
        }


@router.get("/obsidian/duplicates")
def obsidian_duplicates(path: str, threshold: float = 0.72, limit: int = 5):
    try:
        result = find_possible_duplicate_notes(
            relative_path=path,
            threshold=threshold,
            limit=limit,
        )

        try:
            log_event_to_obsidian(
                event="Verificação de duplicata executada.",
                context="/obsidian/duplicates",
                details=(
                    f"Origem: {path} | "
                    f"Possível duplicata: {result.get('possible_duplicate')}"
                ),
            )
        except Exception as log_exc:
            print(f"Erro ao registrar evento de duplicata: {log_exc}")

        return result

    except Exception as e:
        return {
            "found": False,
            "error": str(e),
            "source": path,
        }


@router.post("/obsidian/trash-note")
def obsidian_trash_note(request: TrashNoteRequest):
    if not request.confirm:
        return {
            "moved": False,
            "error": "Confirmação obrigatória. Envie confirm=true para mover para a lixeira.",
            "path": request.path,
        }

    try:
        return move_note_to_trash(
            relative_path=request.path,
            reason=request.reason,
        )

    except Exception as e:
        return {
            "moved": False,
            "error": str(e),
            "path": request.path,
        }