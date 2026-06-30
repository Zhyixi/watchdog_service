"""Dashboard API."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends

from api.deps import get_current_user, get_db_session, get_monitor_repo, get_settings_repo
from repositories.incident_repository import IncidentRepository
from repositories.monitor_repository import MonitorRepository, SettingsRepository
from schemas.watchdog_schemas import DashboardMonitorSummary, DashboardResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
async def get_dashboard(
    _: Annotated[dict[str, Any], Depends(get_current_user)],
    monitor_repo: MonitorRepository = Depends(get_monitor_repo),
    settings_repo: SettingsRepository = Depends(get_settings_repo),
    session=Depends(get_db_session),
):
    settings = settings_repo.get_global_settings()
    incident_repo = IncidentRepository(session)
    monitors = monitor_repo.list_monitors()
    summaries = []
    healthy = 0
    unhealthy = 0
    enabled = 0
    for monitor in monitors:
        if monitor.is_enabled:
            enabled += 1
        if monitor.last_status is True:
            healthy += 1
        elif monitor.last_status is False:
            unhealthy += 1
        summaries.append(
            DashboardMonitorSummary(
                id=monitor.id,
                name=monitor.name,
                code=monitor.code,
                is_enabled=monitor.is_enabled,
                last_status=monitor.last_status,
                last_checked_at=monitor.last_checked_at,
                uptime_24h=monitor_repo.get_uptime_24h(monitor.id),
            )
        )
    return DashboardResponse(
        global_enabled=settings["global_enabled"],
        default_schedule_cron=settings["default_schedule_cron"],
        open_incidents=incident_repo.count_open_incidents(),
        monitors=summaries,
        total_monitors=len(monitors),
        enabled_monitors=enabled,
        healthy_monitors=healthy,
        unhealthy_monitors=unhealthy,
    )
