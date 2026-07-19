from fastapi import APIRouter, HTTPException

from backend.services.system_detail_service import get_live_metrics, get_system_detail

router = APIRouter()


@router.get("/system/detail")
def read_system_detail():
    try:
        return get_system_detail()

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao gerar leitura detalhada do sistema: {exc}",
        )


@router.get("/system/metrics/live")
def read_live_system_metrics():
    try:
        return get_live_metrics()
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao gerar métricas em tempo real: {exc}",
        )
