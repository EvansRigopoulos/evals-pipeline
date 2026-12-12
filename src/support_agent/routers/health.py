from fastapi import APIRouter, Depends, HTTPException

from support_agent.database_service import DBService
from support_agent.dependencies import get_db

router = APIRouter(tags=["health"])

@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(db: DBService = Depends(get_db)) -> dict[str, str]:
    try:
        ok = db.ping()
    except Exception:
        ok = False
    if not ok:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}  