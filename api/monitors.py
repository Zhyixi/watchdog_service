"""Monitor CRUD and actions API."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from api.deps import get_current_user, get_db_session, get_monitor_repo, get_settings_repo
from repositories.incident_repository import IncidentRepository
from repositories.monitor_repository import MonitorRepository, SettingsRepository
from schemas.watchdog_schemas import (
    CheckLogResponse,
    MonitorCreate,
    MonitorResponse,
    MonitorToggleRequest,
    MonitorUpdate,
    NotificationConfigResponse,
    NotificationConfigUpdate,
    RunCheckResponse,
)
from services.monitor_code import ensure_unique_code, slugify_name
from services.monitor_executor import MonitorExecutor

router = APIRouter(prefix="/monitors", tags=["monitors"])


def _get_executor(
    monitor_repo: MonitorRepository = Depends(get_monitor_repo),
    settings_repo: SettingsRepository = Depends(get_settings_repo),
    session=Depends(get_db_session),
) -> MonitorExecutor:
    incident_repo = IncidentRepository(session)
    return MonitorExecutor(monitor_repo, settings_repo, incident_repo)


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
    data = payload.model_dump()
    code = (data.get("code") or "").strip() or slugify_name(payload.name)
    code = ensure_unique_code(repo, code)
    if repo.get_monitor_by_code(code):
        raise HTTPException(status_code=400, detail=f"Monitor code '{code}' already exists")
    data["code"] = code
    return repo.create_monitor(data)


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


@router.post("/{monitor_id}/run-now", response_model=RunCheckResponse)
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


@router.get("/{monitor_id}/notifications", response_model=NotificationConfigResponse)
async def get_monitor_notifications(
    monitor_id: int,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
    settings_repo: SettingsRepository = Depends(get_settings_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    config = settings_repo.get_notification_config(monitor_id)
    if config:
        return config
    global_config = settings_repo.get_notification_config(None)
    if global_config:
        return NotificationConfigResponse(
            id=0,
            monitor_id=monitor_id,
            to_emails=global_config.to_emails,
            cc_emails=global_config.cc_emails,
            bcc_emails=global_config.bcc_emails,
            escalation_enabled=global_config.escalation_enabled,
            escalation_after_minutes=global_config.escalation_after_minutes,
            escalation_to_emails=global_config.escalation_to_emails or [],
            escalation_cc_emails=global_config.escalation_cc_emails or [],
            escalation_bcc_emails=global_config.escalation_bcc_emails or [],
            sender_email=global_config.sender_email,
            sender_password_env_key=global_config.sender_password_env_key,
            slack_webhook_url=global_config.slack_webhook_url,
        )
    return NotificationConfigResponse(id=0, monitor_id=monitor_id)


@router.put("/{monitor_id}/notifications", response_model=NotificationConfigResponse)
async def update_monitor_notifications(
    monitor_id: int,
    payload: NotificationConfigUpdate,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: MonitorRepository = Depends(get_monitor_repo),
    settings_repo: SettingsRepository = Depends(get_settings_repo),
):
    monitor = repo.get_monitor(monitor_id)
    if not monitor:
        raise HTTPException(status_code=404, detail="Monitor not found")
    data = payload.model_dump()
    data["monitor_id"] = monitor_id
    return settings_repo.upsert_notification_config(data)
