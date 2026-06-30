"""Monitor health check execution engine."""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

from models.watchdog_models import WatchdogMonitor
from repositories.incident_repository import IncidentRepository
from repositories.monitor_repository import MonitorRepository, SettingsRepository
from services.alert_service import AlertService

logger = logging.getLogger(__name__)


class MonitorExecutor:
    def __init__(
        self,
        monitor_repo: MonitorRepository,
        settings_repo: SettingsRepository,
        incident_repo: IncidentRepository,
    ):
        self._monitor_repo = monitor_repo
        self._alert_service = AlertService(settings_repo, incident_repo)

    def _execute_http_check(self, monitor: WatchdogMonitor) -> tuple[bool, int | None, str | None, int | None]:
        headers = monitor.headers or {}
        start = time.perf_counter()
        try:
            if monitor.check_type == "http_post_json":
                response = requests.request(
                    method=monitor.method or "POST",
                    url=monitor.url,
                    headers=headers,
                    json=monitor.body,
                    timeout=monitor.timeout_sec,
                )
            else:
                response = requests.request(
                    method=monitor.method or "GET",
                    url=monitor.url,
                    headers=headers,
                    timeout=monitor.timeout_sec,
                )
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            is_ok = response.status_code == monitor.expected_status
            error_message = None if is_ok else f"Unexpected status {response.status_code}"
            return is_ok, elapsed_ms, error_message, response.status_code
        except requests.RequestException as exc:
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return False, elapsed_ms, str(exc), None

    async def run_monitor(self, monitor: WatchdogMonitor) -> dict[str, Any]:
        is_ok, response_time_ms, error_message, status_code = self._execute_http_check(monitor)
        log = self._monitor_repo.add_check_log(
            monitor_id=monitor.id,
            is_ok=is_ok,
            response_time_ms=response_time_ms,
            error_message=error_message,
            status_code=status_code,
        )
        alert_result = await self._alert_service.process_check_result(monitor, is_ok, error_message)
        self._monitor_repo.save_alert_state(monitor)
        logger.info(
            "Monitor %s (%s): ok=%s alert_state=%s notifications=%s",
            monitor.code,
            monitor.name,
            is_ok,
            alert_result.get("alert_state"),
            alert_result.get("notifications"),
        )
        return {
            "monitor_id": monitor.id,
            "monitor_name": monitor.name,
            "monitor_code": monitor.code,
            "is_ok": is_ok,
            "status": "ok" if is_ok else "fail",
            "response_time_ms": response_time_ms,
            "error_message": error_message,
            "status_code": status_code,
            "checked_at": log.checked_at,
            "alert_state": alert_result.get("alert_state"),
            "notifications": alert_result.get("notifications", []),
        }

    async def run_all_enabled(self) -> list[dict[str, Any]]:
        results = []
        for monitor in self._monitor_repo.list_enabled_monitors():
            results.append(await self.run_monitor(monitor))
        return results
