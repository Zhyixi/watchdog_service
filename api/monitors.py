"""Monitor CRUD and actions API."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_current_user, get_monitor_repo, get_settings_repo
from repositories.monitor_repository import MonitorRepository, SettingsRepository
from schemas.watchdog_schemas import (
    CheckLogResponse,
    MonitorCreate,
    MonitorResponse,
    MonitorToggleRequest,
    MonitorUpdate,
)
from services.monitor_executor import MonitorExecutor
from services.notification_service import NotificationService

router = APIRouter(prefix="/monitors", tags=["monitors"])


def _get_executor(
    monitor_repo: MonitorRepository = Depends(get_monitor_repo),
    settings_repo: SettingsRepository = Depends(get_settings_repo),
) -> MonitorExecutor:
    return MonitorExecutor(monitor_repo, NotificationService(monitor_repo, settings_repo))


@router.get("", response_model=list[MonitorResponse])
async def list_monitors(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    return repo.list_monitors()


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
async def create_monitor(
    payload: MonitorCreate,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    if repo.get_monitor_by_code(payload.code):
        raise HTTPException(status_code=400, detail=f"Monitor code '{payload.code}' already exists")
    return repo.create_monitor(payload.model_dump())


@router.get("/{monitor_id}", response_model=MonitorResponse)
async def get_monitor(
    monitor_id: int,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return monitor


@router.put("/{monitor_id}", response_model=MonitorResponse)
async def update_monitor(
    monitor_id: int,
    payload: MonitorUpdate,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return repo.update_monitor(monitor, payload.model_dump(exclude_unset=True))


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(
    monitor_id: int,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    repo.delete_monitor(monitor)


@router.patch("/{monitor_id}/toggle", response_model=MonitorResponse)
async def toggle_monitor(
    monitor_id: int,
    payload: MonitorToggleRequest,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return repo.update_monitor(monitor, {"is_enabled": payload.is_enabled})


@router.post("/{monitor_id}/run-now")
async def run_monitor_now(
    monitor_id: int,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
    executor: MonitorExecutor = Depends(_get_executor),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return await executor.run_monitor(monitor)


@router.get("/{monitor_id}/history")
async def get_monitor_history(
    monitor_id: int,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    since_hours: int | None = Query(default=None, ge=1, le=720),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    since = None
    if since_hours:
        since = datetime.utcnow() - timedelta(hours=since_hours)
    logs, total = repo.get_history(monitor_id, limit=limit, offset=offset, since=since)
    return {
        "items": [CheckLogResponse.model_validate(log) for log in logs],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
