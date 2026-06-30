"""Global and notification settings API."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from api.deps import get_current_user, get_settings_repo
from repositories.monitor_repository import SettingsRepository
from schemas.watchdog_schemas import (
    GlobalSettingsResponse,
    GlobalSettingsUpdate,
    NotificationConfigResponse,
    NotificationConfigUpdate,
)

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/global", response_model=GlobalSettingsResponse)
async def get_global_settings(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: SettingsRepository = Depends(get_settings_repo),
):
    return repo.get_global_settings()


@router.put("/global", response_model=GlobalSettingsResponse)
async def update_global_settings(
    payload: GlobalSettingsUpdate,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: SettingsRepository = Depends(get_settings_repo),
):
    return repo.update_global_settings(payload.model_dump(exclude_unset=True))


@router.get("/notifications", response_model=list[NotificationConfigResponse])
async def list_notification_configs(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: SettingsRepository = Depends(get_settings_repo),
):
    return repo.list_notification_configs()


@router.put("/notifications", response_model=NotificationConfigResponse)
async def upsert_notification_config(
    payload: NotificationConfigUpdate,
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    repo: SettingsRepository = Depends(get_settings_repo),
):
    return repo.upsert_notification_config(payload.model_dump())
