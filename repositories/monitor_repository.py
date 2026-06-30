"""Watchdog monitor and settings repositories."""

from __future__ import annotations

import datetime
import json
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from models.watchdog_models import (
    WatchdogCheckLog,
    WatchdogGlobalSetting,
    WatchdogMonitor,
    WatchdogNotificationConfig,
)

DEFAULT_SCHEDULE_CRON = "0,10,20,30,40,50"
GLOBAL_ENABLED_KEY = "global_enabled"
DEFAULT_SCHEDULE_KEY = "default_schedule_cron"


class MonitorRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_monitors(self) -> list[WatchdogMonitor]:
        return list(self._session.scalars(select(WatchdogMonitor).order_by(WatchdogMonitor.id)).all())

    def get_monitor(self, monitor_id: int) -> WatchdogMonitor | None:
        return self._session.get(WatchdogMonitor, monitor_id)

    def get_monitor_by_code(self, code: str) -> WatchdogMonitor | None:
        return self._session.scalar(select(WatchdogMonitor).where(WatchdogMonitor.code == code))

    def create_monitor(self, data: dict[str, Any]) -> WatchdogMonitor:
        monitor = WatchdogMonitor(**data)
        self._session.add(monitor)
        self._session.commit()
        self._session.refresh(monitor)
        return monitor

    def update_monitor(self, monitor: WatchdogMonitor, data: dict[str, Any]) -> WatchdogMonitor:
        for key, value in data.items():
            if value is not None:
                setattr(monitor, key, value)
        monitor.updated_at = datetime.datetime.utcnow()
        self._session.commit()
        self._session.refresh(monitor)
        return monitor

    def delete_monitor(self, monitor: WatchdogMonitor) -> None:
        self._session.delete(monitor)
        self._session.commit()

    def list_enabled_monitors(self) -> list[WatchdogMonitor]:
        return list(
            self._session.scalars(
                select(WatchdogMonitor).where(WatchdogMonitor.is_enabled.is_(True)).order_by(WatchdogMonitor.id)
            ).all()
        )

    def add_check_log(
        self,
        monitor_id: int,
        is_ok: bool,
        response_time_ms: int | None,
        error_message: str | None,
        status_code: int | None,
        checked_at: datetime.datetime | None = None,
    ) -> WatchdogCheckLog:
        log = WatchdogCheckLog(
            monitor_id=monitor_id,
            checked_at=checked_at or datetime.datetime.utcnow(),
            is_ok=is_ok,
            response_time_ms=response_time_ms,
            error_message=error_message,
            status_code=status_code,
        )
        self._session.add(log)
        monitor = self.get_monitor(monitor_id)
        if monitor:
            monitor.last_status = is_ok
            monitor.last_checked_at = log.checked_at
        self._session.commit()
        self._session.refresh(log)
        return log

    def get_history(
        self,
        monitor_id: int,
        limit: int = 100,
        offset: int = 0,
        since: datetime.datetime | None = None,
    ) -> tuple[list[WatchdogCheckLog], int]:
        query = select(WatchdogCheckLog).where(WatchdogCheckLog.monitor_id == monitor_id)
        count_query = select(func.count()).select_from(WatchdogCheckLog).where(
            WatchdogCheckLog.monitor_id == monitor_id
        )
        if since:
            query = query.where(WatchdogCheckLog.checked_at >= since)
            count_query = count_query.where(WatchdogCheckLog.checked_at >= since)
        total = self._session.scalar(count_query) or 0
        logs = list(
            self._session.scalars(
                query.order_by(desc(WatchdogCheckLog.checked_at)).offset(offset).limit(limit)
            ).all()
        )
        return logs, total

    def get_uptime_24h(self, monitor_id: int) -> float | None:
        since = datetime.datetime.utcnow() - datetime.timedelta(hours=24)
        total = self._session.scalar(
            select(func.count())
            .select_from(WatchdogCheckLog)
            .where(WatchdogCheckLog.monitor_id == monitor_id, WatchdogCheckLog.checked_at >= since)
        )
        if not total:
            return None
        ok_count = self._session.scalar(
            select(func.count())
            .select_from(WatchdogCheckLog)
            .where(
                WatchdogCheckLog.monitor_id == monitor_id,
                WatchdogCheckLog.checked_at >= since,
                WatchdogCheckLog.is_ok.is_(True),
            )
        )
        return round((ok_count or 0) / total * 100, 2)

    def mark_notified(self, monitor: WatchdogMonitor) -> None:
        monitor.last_notified_at = datetime.datetime.utcnow()
        self._session.commit()

    def save_alert_state(self, monitor: WatchdogMonitor) -> None:
        self._session.commit()
        self._session.refresh(monitor)


class SettingsRepository:
    def __init__(self, session: Session):
        self._session = session

    def _get_setting(self, key: str) -> WatchdogGlobalSetting | None:
        return self._session.scalar(select(WatchdogGlobalSetting).where(WatchdogGlobalSetting.key == key))

    def _set_setting(self, key: str, value: str) -> WatchdogGlobalSetting:
        setting = self._get_setting(key)
        if setting:
            setting.value = value
        else:
            setting = WatchdogGlobalSetting(key=key, value=value)
            self._session.add(setting)
        self._session.commit()
        self._session.refresh(setting)
        return setting

    def get_global_settings(self) -> dict[str, Any]:
        schedule = self._get_setting(DEFAULT_SCHEDULE_KEY)
        enabled = self._get_setting(GLOBAL_ENABLED_KEY)
        return {
            "default_schedule_cron": schedule.value if schedule else DEFAULT_SCHEDULE_CRON,
            "global_enabled": (enabled.value if enabled else "true").lower() == "true",
        }

    def update_global_settings(self, data: dict[str, Any]) -> dict[str, Any]:
        if data.get("default_schedule_cron") is not None:
            self._set_setting(DEFAULT_SCHEDULE_KEY, data["default_schedule_cron"])
        if data.get("global_enabled") is not None:
            self._set_setting(GLOBAL_ENABLED_KEY, "true" if data["global_enabled"] else "false")
        return self.get_global_settings()

    def ensure_defaults(self) -> None:
        if not self._get_setting(DEFAULT_SCHEDULE_KEY):
            self._set_setting(DEFAULT_SCHEDULE_KEY, DEFAULT_SCHEDULE_CRON)
        if not self._get_setting(GLOBAL_ENABLED_KEY):
            self._set_setting(GLOBAL_ENABLED_KEY, "true")

    def get_notification_config(self, monitor_id: int | None = None) -> WatchdogNotificationConfig | None:
        return self._session.scalar(
            select(WatchdogNotificationConfig).where(WatchdogNotificationConfig.monitor_id == monitor_id)
        )

    def upsert_notification_config(self, data: dict[str, Any]) -> WatchdogNotificationConfig:
        monitor_id = data.get("monitor_id")
        config = self.get_notification_config(monitor_id)
        if config:
            for key, value in data.items():
                if value is not None:
                    setattr(config, key, value)
        else:
            config = WatchdogNotificationConfig(**data)
            self._session.add(config)
        self._session.commit()
        self._session.refresh(config)
        return config

    def list_notification_configs(self) -> list[WatchdogNotificationConfig]:
        return list(self._session.scalars(select(WatchdogNotificationConfig).order_by(WatchdogNotificationConfig.id)).all())
