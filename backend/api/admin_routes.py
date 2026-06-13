from fastapi import APIRouter, HTTPException

from backend.core.runtime_state import (
    get_runtime_state,
    set_access_profile,
    set_muted,
)

router = APIRouter(prefix="/admin", tags=['Admin'])

@router.get("/runtime")
def get_runtime():
    state = get_runtime_state()

    return {
        "ok": True,
        "access_profile": state.access_profile,
        "muted": state.muted,
    }

@router.post("/public-mode/on")
def enable_public_mode():
    state = set_access_profile("public")

    return{
        "ok": True,
        "message": "Modo público ativado",
        "access_profile": state.access_profile,
        "muted": state.muted,
    }

@router.post("/public-mode/off")
def enable_public_mode():
    state = set_access_profile("private")

    return{
        "ok": True,
        "message": "Modo privado ativado",
        "access_profile": state.access_profile,
        "muted": state.muted,
    }

@router.post("/mute")
def mute_helix():
    state = set_muted(True)

    return{
        "ok": True,
        "message": "Helix mutada",
        "access_profile": state.access_profile,
        "muted": state.muted,
    }

@router.post("/unmute")
def unmute_helix():
    state = set_muted(False)

    return{
        "ok": True,
        "message": "Helix desmutada",
        "access_profile": state.access_profile,
        "muted": state.muted,
    }