"""Email and optional Slack notifications for monitor failures."""

from __future__ import annotations

import datetime
import logging
import os

from common.utils import send_internal_email
from models.watchdog_models import WatchdogMonitor
from repositories.monitor_repository import MonitorRepository, SettingsRepository

logger = logging.getLogger(__name__)

DEFAULT_TO_EMAILS = [
    "Sean_Chang@compal.com",
    "Simpson_Huang@compal.com",
    "Melody_Wu@compal.com",
    "KellyK_Huang@compal.com",
]
DEFAULT_SENDER_EMAIL = "GAD_notifier_dog@compal.com"
DEFAULT_SENDER_PASSWORD_ENV = "WATCHDOG_SENDER_PASSWORD"


class NotificationService:
    def __init__(self, monitor_repo: MonitorRepository, settings_repo: SettingsRepository):
        self._monitor_repo = monitor_repo
        self._settings_repo = settings_repo

    def _should_notify(self, monitor: WatchdogMonitor) -> bool:
        if not monitor.notify_on_failure:
            return False
        if monitor.last_notified_at and monitor.notify_cooldown_min > 0:
            cooldown = datetime.timedelta(minutes=monitor.notify_cooldown_min)
            if datetime.datetime.utcnow() - monitor.last_notified_at < cooldown:
                return False
        return True

    def _resolve_config(self, monitor: WatchdogMonitor) -> dict:
        config = self._settings_repo.get_notification_config(monitor.id)
        global_config = self._settings_repo.get_notification_config(None)
        source = config or global_config
        password_env = DEFAULT_SENDER_PASSWORD_ENV
        sender_email = DEFAULT_SENDER_EMAIL
        to_emails = DEFAULT_TO_EMAILS
        cc_emails: list[str] = []
        bcc_emails: list[str] = []
        if source:
            to_emails = source.to_emails or to_emails
            cc_emails = source.cc_emails or []
            bcc_emails = source.bcc_emails or []
            sender_email = source.sender_email or sender_email
            password_env = source.sender_password_env_key or password_env
        sender_password = os.getenv(password_env, os.getenv("WATCHDOG_SENDER_PASSWORD", "xxxxxx"))
        return {
            "to_emails": to_emails,
            "cc_emails": cc_emails,
            "bcc_emails": bcc_emails,
            "sender_email": sender_email,
            "sender_password": sender_password,
        }

    async def notify_failure(self, monitor: WatchdogMonitor, error_message: str | None) -> None:
        if not self._should_notify(monitor):
            logger.info("Skip notification for %s due to cooldown or settings", monitor.code)
            return
        cfg = self._resolve_config(monitor)
        now = datetime.datetime.now()
        subject = f"{now}: {monitor.name} 系統錯誤 ({monitor.environment})"
        body = f"監測項目：{monitor.name}\nURL：{monitor.url}\n錯誤：{error_message or 'Unknown error'}\n請確認服務狀態"
        try:
            send_internal_email(
                subject=subject,
                body=body,
                to_emails=cfg["to_emails"],
                cc_emails=cfg["cc_emails"],
                bcc_emails=cfg["bcc_emails"],
                sender_email=cfg["sender_email"],
                sender_password=cfg["sender_password"],
            )
            self._monitor_repo.mark_notified(monitor)
        except Exception:
            logger.exception("Failed to send notification for monitor %s", monitor.code)
