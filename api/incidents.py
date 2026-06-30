"""Incident API routes."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query

from api.deps import get_current_user, get_db_session
from repositories.incident_repository import IncidentRepository
from schemas.watchdog_schemas import IncidentListResponse, IncidentResponse

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=IncidentListResponse)
async def list_incidents(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    session=Depends(get_db_session),
    monitor_id: int | None = None,
    status: str | None = Query(default=None, pattern="^(open|resolved)$"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    repo = IncidentRepository(session)
    items, total = repo.list_incidents(monitor_id=monitor_id, status=status, limit=limit, offset=offset)
    return {
        "items": [IncidentResponse(**item) for item in items],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
