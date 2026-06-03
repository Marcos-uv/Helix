from fastapi import APIRouter, HTTPException

from backend.services.system_diagnostic_service import get_system_diagnostic

router = APIRouter()


@router.get("/system/diagnostic/deep")
def read_system_diagnostic():
    try:
        return get_system_diagnostic()

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao gerar diagnóstico do sistema: {exc}",
        )