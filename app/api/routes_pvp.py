from fastapi import APIRouter

router = APIRouter(prefix="/pvp", tags=["PvP"])


@router.get("/health")
def pvp_health():
    return {
        "message": "PvP routes active",
        "status": "ok"
    }