"""Watchdog management ORM models."""

import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)

from database.database import Base


class WatchdogMonitor(Base):
    __tablename__ = "watchdog_monitors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(128), nullable=False)
    code = Column(String(64), unique=True, nullable=False, index=True)
    check_type = Column(String(32), nullable=False, default="http_get")
    url = Column(String(512), nullable=False)
    method = Column(String(16), nullable=False, default="GET")
    headers = Column(JSON, nullable=True)
    body = Column(JSON, nullable=True)
    timeout_sec = Column(Integer, nullable=False, default=5)
    expected_status = Column(Integer, nullable=False, default=200)
    is_enabled = Column(Boolean, nullable=False, default=True)
    notify_on_failure = Column(Boolean, nullable=False, default=True)
    notify_on_recovery = Column(Boolean, nullable=False, default=True)
    notify_cooldown_min = Column(Integer, nullable=False, default=30)
    failure_threshold = Column(Integer, nullable=False, default=2)
    remind_interval_hours = Column(Integer, nullable=False, default=8)
    alert_state = Column(String(16), nullable=False, default="ok")
    consecutive_failures = Column(Integer, nullable=False, default=0)
    alert_started_at = Column(DateTime, nullable=True)
    last_owner_notified_at = Column(DateTime, nullable=True)
    escalation_notified = Column(Boolean, nullable=False, default=False)
    schedule_cron = Column(String(64), nullable=True)
    environment = Column(String(32), nullable=False, default="prod")
    description = Column(Text, nullable=True)
    legacy_table_name = Column(String(128), nullable=True)
    last_status = Column(Boolean, nullable=True)
    last_checked_at = Column(DateTime, nullable=True)
    last_notified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.datetime.utcnow,
        onupdate=datetime.datetime.utcnow,
    )


class WatchdogCheckLog(Base):
    __tablename__ = "watchdog_check_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    monitor_id = Column(Integer, ForeignKey("watchdog_monitors.id"), nullable=False, index=True)
    checked_at = Column(DateTime, nullable=False, index=True)
    is_ok = Column(Boolean, nullable=False)
    response_time_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    status_code = Column(Integer, nullable=True)


class WatchdogNotificationConfig(Base):
    __tablename__ = "watchdog_notification_configs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    monitor_id = Column(Integer, ForeignKey("watchdog_monitors.id"), nullable=True, unique=True)
    to_emails = Column(JSON, nullable=False, default=list)
    cc_emails = Column(JSON, nullable=False, default=list)
    bcc_emails = Column(JSON, nullable=False, default=list)
    escalation_enabled = Column(Boolean, nullable=False, default=False)
    escalation_after_minutes = Column(Integer, nullable=False, default=60)
    escalation_to_emails = Column(JSON, nullable=False, default=list)
    escalation_cc_emails = Column(JSON, nullable=False, default=list)
    escalation_bcc_emails = Column(JSON, nullable=False, default=list)
    sender_email = Column(String(255), nullable=True)
    sender_password_env_key = Column(String(128), nullable=False, default="WATCHDOG_SENDER_PASSWORD")
    slack_webhook_url = Column(String(512), nullable=True)


class WatchdogIncident(Base):
    __tablename__ = "watchdog_incidents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    monitor_id = Column(Integer, ForeignKey("watchdog_monitors.id"), nullable=False, index=True)
    status = Column(String(16), nullable=False, default="open", index=True)
    started_at = Column(DateTime, nullable=False, index=True)
    resolved_at = Column(DateTime, nullable=True)
    failure_count = Column(Integer, nullable=False, default=0)
    first_error = Column(Text, nullable=True)
    last_error = Column(Text, nullable=True)
    owner_notifications_sent = Column(Integer, nullable=False, default=0)
    escalation_sent = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.datetime.utcnow)


class WatchdogGlobalSetting(Base):
    __tablename__ = "watchdog_global_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(64), unique=True, nullable=False)
    value = Column(Text, nullable=False)
