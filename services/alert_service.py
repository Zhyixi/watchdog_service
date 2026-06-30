"""Alert state machine and email notifications."""

from __future__ import annotations

import datetime
import logging
import os
from typing import Any

from common.utils import send_internal_email
from models.watchdog_models import WatchdogIncident, WatchdogMonitor
from repositories.incident_repository import IncidentRepository
from repositories.monitor_repository import SettingsRepository

logger = logging.getLogger(__name__)

DEFAULT_OWNERS = [
    "Sean_Chang@compal.com",
    "Simpson_Huang@compal.com",
    "Melody_Wu@compal.com",
    "KellyK_Huang@compal.com",
]
DEFAULT_SENDER_EMAIL = "GAD_notifier_dog@compal.com"
DEFAULT_SENDER_PASSWORD_ENV = "WATCHDOG_SENDER_PASSWORD"


class AlertService:
    def __init__(self, settings_repo: SettingsRepository, incident_repo: IncidentRepository):
        self._settings_repo = settings_repo
        self._incident_repo = incident_repo

    def _resolve_notification(self, monitor: WatchdogMonitor) -> dict[str, Any]:
        monitor_cfg = self._settings_repo.get_notification_config(monitor.id)
        global_cfg = self._settings_repo.get_notification_config(None)
        cfg = monitor_cfg or global_cfg

        sender_email = DEFAULT_SENDER_EMAIL
        password_env = DEFAULT_SENDER_PASSWORD_ENV
        owners_to = DEFAULT_OWNERS.copy()
        owners_cc: list[str] = []
        owners_bcc: list[str] = []
        escalation_enabled = False
        escalation_after_minutes = 60
        escalation_to: list[str] = []
        escalation_cc: list[str] = []
        escalation_bcc: list[str] = []

        if global_cfg:
            owners_to = global_cfg.to_emails or owners_to
            owners_cc = global_cfg.cc_emails or []
            owners_bcc = global_cfg.bcc_emails or []
            sender_email = global_cfg.sender_email or sender_email
            password_env = global_cfg.sender_password_env_key or password_env
            escalation_enabled = bool(global_cfg.escalation_enabled)
            escalation_after_minutes = global_cfg.escalation_after_minutes or 60
            escalation_to = global_cfg.escalation_to_emails or []
            escalation_cc = global_cfg.escalation_cc_emails or []
            escalation_bcc = global_cfg.escalation_bcc_emails or []

        if monitor_cfg:
            if monitor_cfg.to_emails:
                owners_to = monitor_cfg.to_emails
            if monitor_cfg.cc_emails is not None:
                owners_cc = monitor_cfg.cc_emails
            if monitor_cfg.bcc_emails is not None:
                owners_bcc = monitor_cfg.bcc_emails
            if monitor_cfg.sender_email:
                sender_email = monitor_cfg.sender_email
            if monitor_cfg.sender_password_env_key:
                password_env = monitor_cfg.sender_password_env_key
            escalation_enabled = bool(monitor_cfg.escalation_enabled)
            escalation_after_minutes = monitor_cfg.escalation_after_minutes or escalation_after_minutes
            if monitor_cfg.escalation_to_emails is not None:
                escalation_to = monitor_cfg.escalation_to_emails
            if monitor_cfg.escalation_cc_emails is not None:
                escalation_cc = monitor_cfg.escalation_cc_emails
            if monitor_cfg.escalation_bcc_emails is not None:
                escalation_bcc = monitor_cfg.escalation_bcc_emails

        sender_password = os.getenv(password_env, os.getenv("WATCHDOG_SENDER_PASSWORD", "xxxxxx"))
        return {
            "owners_to": owners_to,
            "owners_cc": owners_cc,
            "owners_bcc": owners_bcc,
            "escalation_enabled": escalation_enabled,
            "escalation_after_minutes": escalation_after_minutes,
            "escalation_to": escalation_to,
            "escalation_cc": escalation_cc,
            "escalation_bcc": escalation_bcc,
            "sender_email": sender_email,
            "sender_password": sender_password,
        }

    def _send_email(
        self,
        subject: str,
        body: str,
        to_emails: list[str],
        cc_emails: list[str],
        bcc_emails: list[str],
        sender_email: str,
        sender_password: str,
    ) -> bool:
        if not to_emails:
            logger.warning("Skip email '%s' because recipients are empty", subject)
            return False
        try:
            send_internal_email(
                subject=subject,
                body=body,
                to_emails=to_emails,
                cc_emails=cc_emails,
                bcc_emails=bcc_emails,
                sender_email=sender_email,
                sender_password=sender_password,
            )
            return True
        except Exception:
            logger.exception("Failed to send email: %s", subject)
            return False

    def _format_body(
        self,
        monitor: WatchdogMonitor,
        incident: WatchdogIncident | None,
        error_message: str | None,
        event_type: str,
    ) -> str:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [
            f"事件類型：{event_type}",
            f"時間：{now}",
            f"監測項目：{monitor.name}",
            f"代碼：{monitor.code}",
            f"URL：{monitor.url}",
            f"環境：{monitor.environment}",
        ]
        if error_message:
            lines.append(f"錯誤：{error_message}")
        if incident:
            duration = int(
                ((incident.resolved_at or datetime.datetime.utcnow()) - incident.started_at).total_seconds() // 60
            )
            lines.extend(
                [
                    f"事件 ID：{incident.id}",
                    f"開始時間：{incident.started_at}",
                    f"已持續：{duration} 分鐘",
                    f"失敗次數：{incident.failure_count}",
                ]
            )
        lines.append("請確認服務狀態。")
        return "\n".join(lines)

    def _notify_owners(
        self,
        monitor: WatchdogMonitor,
        incident: WatchdogIncident | None,
        cfg: dict[str, Any],
        subject: str,
        event_type: str,
        error_message: str | None,
    ) -> bool:
        body = self._format_body(monitor, incident, error_message, event_type)
        sent = self._send_email(
            subject=subject,
            body=body,
            to_emails=cfg["owners_to"],
            cc_emails=cfg["owners_cc"],
            bcc_emails=cfg["owners_bcc"],
            sender_email=cfg["sender_email"],
            sender_password=cfg["sender_password"],
        )
        if sent and incident:
            self._incident_repo.mark_owner_notified(incident)
        return sent

    def _notify_escalation(
        self,
        monitor: WatchdogMonitor,
        incident: WatchdogIncident,
        cfg: dict[str, Any],
        error_message: str | None,
    ) -> bool:
        if not cfg["escalation_enabled"] or not cfg["escalation_to"]:
            return False
        now = datetime.datetime.now()
        subject = f"{now}: [升級] {monitor.name} 持續異常 ({monitor.environment})"
        body = self._format_body(monitor, incident, error_message, "升級告警 (Level 2)")
        sent = self._send_email(
            subject=subject,
            body=body,
            to_emails=cfg["escalation_to"],
            cc_emails=cfg["escalation_cc"],
            bcc_emails=cfg["escalation_bcc"],
            sender_email=cfg["sender_email"],
            sender_password=cfg["sender_password"],
        )
        if sent:
            self._incident_repo.mark_escalation_sent(incident)
        return sent

    async def process_check_result(
        self,
        monitor: WatchdogMonitor,
        is_ok: bool,
        error_message: str | None,
    ) -> dict[str, Any]:
        now = datetime.datetime.utcnow()
        cfg = self._resolve_notification(monitor)
        notifications: list[str] = []

        if is_ok:
            if monitor.alert_state == "alerting":
                incident = self._incident_repo.get_open_incident(monitor.id)
                if monitor.notify_on_recovery:
                    subject = f"{datetime.datetime.now()}: [恢復] {monitor.name} 已恢復正常"
                    if self._notify_owners(monitor, incident, cfg, subject, "服務恢復 (Level 1)", None):
                        notifications.append("recovery_owners")
                    if incident and incident.escalation_sent and cfg["escalation_to"]:
                        if self._send_email(
                            subject=subject,
                            body=self._format_body(monitor, incident, None, "服務恢復 (Level 2)"),
                            to_emails=cfg["escalation_to"],
                            cc_emails=cfg["escalation_cc"],
                            bcc_emails=cfg["escalation_bcc"],
                            sender_email=cfg["sender_email"],
                            sender_password=cfg["sender_password"],
                        ):
                            notifications.append("recovery_escalation")
                if incident:
                    self._incident_repo.resolve_incident(incident)

            monitor.alert_state = "ok"
            monitor.consecutive_failures = 0
            monitor.alert_started_at = None
            monitor.last_owner_notified_at = None
            monitor.escalation_notified = False
            return {"alert_state": "ok", "notifications": notifications}

        if not monitor.notify_on_failure:
            monitor.consecutive_failures += 1
            monitor.alert_state = "failing" if monitor.alert_state == "ok" else monitor.alert_state
            return {"alert_state": monitor.alert_state, "notifications": notifications}

        monitor.consecutive_failures += 1
        threshold = monitor.failure_threshold or 2

        if monitor.alert_state == "ok":
            monitor.alert_state = "failing"

        if monitor.alert_state == "failing" and monitor.consecutive_failures >= threshold:
            monitor.alert_state = "alerting"
            monitor.alert_started_at = now
            monitor.last_owner_notified_at = now
            monitor.escalation_notified = False
            incident = self._incident_repo.create_incident(monitor.id, error_message)
            subject = f"{datetime.datetime.now()}: [異常] {monitor.name} 服務異常"
            if self._notify_owners(monitor, incident, cfg, subject, "首次異常 (Level 1)", error_message):
                notifications.append("initial_alert")
            return {"alert_state": "alerting", "notifications": notifications, "incident_id": incident.id}

        if monitor.alert_state == "alerting":
            incident = self._incident_repo.get_open_incident(monitor.id)
            if not incident:
                incident = self._incident_repo.create_incident(monitor.id, error_message)
                monitor.alert_started_at = now
                monitor.last_owner_notified_at = now
            else:
                self._incident_repo.update_incident_failure(incident, error_message)

            remind_hours = monitor.remind_interval_hours or 8
            if monitor.last_owner_notified_at and now - monitor.last_owner_notified_at >= datetime.timedelta(
                hours=remind_hours
            ):
                subject = f"{datetime.datetime.now()}: [仍在異常] {monitor.name} 仍未恢復"
                if self._notify_owners(monitor, incident, cfg, subject, "仍在異常 (Level 1)", error_message):
                    monitor.last_owner_notified_at = now
                    notifications.append("remind_alert")

            if (
                cfg["escalation_enabled"]
                and not monitor.escalation_notified
                and monitor.alert_started_at
                and now - monitor.alert_started_at >= datetime.timedelta(minutes=cfg["escalation_after_minutes"])
            ):
                if self._notify_escalation(monitor, incident, cfg, error_message):
                    monitor.escalation_notified = True
                    notifications.append("escalation_alert")

            return {
                "alert_state": "alerting",
                "notifications": notifications,
                "incident_id": incident.id if incident else None,
            }

        return {"alert_state": monitor.alert_state, "notifications": notifications}
