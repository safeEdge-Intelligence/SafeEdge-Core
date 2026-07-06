from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import SessionDep
from app.schemas.common import HealthStatus

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthStatus, summary="Liveness probe")
async def liveness() -> HealthStatus:
    """Process is up. Does not touch the database."""
    return HealthStatus(status="ok")


@router.get("/health/db", response_model=HealthStatus, summary="Readiness probe")
async def readiness(session: SessionDep) -> HealthStatus:
    """Process is up AND can reach Postgres."""
    try:
        await session.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - surfaced verbatim to the health caller
        return HealthStatus(status="down", detail=str(exc))
    return HealthStatus(status="ok", detail="database reachable")
