"""Incident repository helpers."""

from __future__ import annotations

import datetime
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from models.watchdog_models import WatchdogIncident, WatchdogMonitor


class IncidentRepository:
    def __init__(self, session: Session):
        self._session = session

    def get_open_incident(self, monitor_id: int) -> WatchdogIncident | None:
        return self._session.scalar(
            select(WatchdogIncident).where(
                WatchdogIncident.monitor_id == monitor_id,
                WatchdogIncident.status == "open",
            )
        )

    def create_incident(self, monitor_id: int, error_message: str | None) -> WatchdogIncident:
        now = datetime.datetime.utcnow()
        incident = WatchdogIncident(
            monitor_id=monitor_id,
            status="open",
            started_at=now,
            failure_count=1,
            first_error=error_message,
            last_error=error_message,
        )
        self._session.add(incident)
        self._session.commit()
        self._session.refresh(incident)
        return incident

    def update_incident_failure(self, incident: WatchdogIncident, error_message: str | None) -> None:
        incident.failure_count += 1
        incident.last_error = error_message
        self._session.commit()

    def resolve_incident(self, incident: WatchdogIncident) -> None:
        incident.status = "resolved"
        incident.resolved_at = datetime.datetime.utcnow()
        self._session.commit()

    def mark_owner_notified(self, incident: WatchdogIncident) -> None:
        incident.owner_notifications_sent += 1
        self._session.commit()

    def mark_escalation_sent(self, incident: WatchdogIncident) -> None:
        incident.escalation_sent = True
        self._session.commit()

    def list_incidents(
        self,
        monitor_id: int | None = None,
        status: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        query = select(WatchdogIncident, WatchdogMonitor.name, WatchdogMonitor.code).join(
            WatchdogMonitor, WatchdogMonitor.id == WatchdogIncident.monitor_id
        )
        count_query = select(func.count()).select_from(WatchdogIncident)
        if monitor_id:
            query = query.where(WatchdogIncident.monitor_id == monitor_id)
            count_query = count_query.where(WatchdogIncident.monitor_id == monitor_id)
        if status:
            query = query.where(WatchdogIncident.status == status)
            count_query = count_query.where(WatchdogIncident.status == status)
        total = self._session.scalar(count_query) or 0
        rows = self._session.execute(
            query.order_by(desc(WatchdogIncident.started_at)).offset(offset).limit(limit)
        ).all()
        items = []
        for incident, monitor_name, monitor_code in rows:
            duration = None
            end = incident.resolved_at or datetime.datetime.utcnow()
            duration = int((end - incident.started_at).total_seconds() // 60)
            items.append(
                {
                    "id": incident.id,
                    "monitor_id": incident.monitor_id,
                    "monitor_name": monitor_name,
                    "monitor_code": monitor_code,
                    "status": incident.status,
                    "started_at": incident.started_at,
                    "resolved_at": incident.resolved_at,
                    "duration_minutes": duration,
                    "failure_count": incident.failure_count,
                    "first_error": incident.first_error,
                    "last_error": incident.last_error,
                    "owner_notifications_sent": incident.owner_notifications_sent,
                    "escalation_sent": incident.escalation_sent,
                }
            )
        return items, total

    def count_open_incidents(self) -> int:
        return self._session.scalar(
            select(func.count()).select_from(WatchdogIncident).where(WatchdogIncident.status == "open")
        ) or 0
