"""Database initialization and legacy data migration."""

from __future__ import annotations

import argparse
import datetime
import logging
import sys

sys.path.extend([".", ".."])

from sqlalchemy import inspect, text

from configs.config import MYSQL_URL
from database.database import Base, Database
from models.watchdog_models import (
    WatchdogCheckLog,
    WatchdogGlobalSetting,
    WatchdogMonitor,
    WatchdogNotificationConfig,
)
from repositories.monitor_repository import SettingsRepository

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SEED_MONITORS = [
    {
        "name": "FACA 正式區",
        "code": "pefaca_prod",
        "check_type": "http_get",
        "url": "http://10.129.128.25:43999/api/v1/common/check_backend",
        "method": "GET",
        "timeout_sec": 5,
        "expected_status": 200,
        "is_enabled": True,
        "notify_on_failure": True,
        "environment": "prod",
        "legacy_table_name": "pefaca_status",
        "description": "PEFACA backend health check",
    },
    {
        "name": "DPCT 正式區",
        "code": "dpct_prod",
        "check_type": "http_get",
        "url": "http://10.129.148.55:44009/health",
        "method": "GET",
        "timeout_sec": 5,
        "expected_status": 200,
        "is_enabled": True,
        "notify_on_failure": False,
        "environment": "prod",
        "legacy_table_name": "dpct_status",
        "description": "DPCT backend health check",
    },
    {
        "name": "FACA vLLM",
        "code": "pefaca_vllm",
        "check_type": "http_post_json",
        "url": "http://10.129.128.71:8080/v1/chat/completions",
        "method": "POST",
        "headers": {"Content-Type": "application/json"},
        "body": {
            "model": "huggingface/hub/models--Qwen--Qwen3-8B/snapshots/9c925d64d72725edaf899c6cb9c377fd0709d9c5",
            "messages": [{"role": "user", "content": "Hello, are you alive? `Y` or `N`"}],
            "max_tokens": 10,
        },
        "timeout_sec": 10,
        "expected_status": 200,
        "is_enabled": False,
        "notify_on_failure": True,
        "environment": "prod",
        "legacy_table_name": "pefaca_vllm_status",
        "description": "PEFACA vLLM service check",
    },
    {
        "name": "DPM Status",
        "code": "dpm",
        "check_type": "http_get",
        "url": "http://localhost/health",
        "method": "GET",
        "timeout_sec": 5,
        "expected_status": 200,
        "is_enabled": False,
        "notify_on_failure": False,
        "environment": "prod",
        "legacy_table_name": "dpm_status",
        "description": "Legacy DPM monitor (disabled until URL configured)",
    },
    {
        "name": "Ollama 10",
        "code": "ollama_10",
        "check_type": "http_get",
        "url": "http://localhost/health",
        "method": "GET",
        "timeout_sec": 5,
        "expected_status": 200,
        "is_enabled": False,
        "notify_on_failure": False,
        "environment": "prod",
        "legacy_table_name": "ollama_10_status",
        "description": "Legacy Ollama monitor (disabled until URL configured)",
    },
]

LEGACY_TABLES = [
    ("pefaca_status", "pefaca_prod"),
    ("dpct_status", "dpct_prod"),
    ("pefaca_vllm_status", "pefaca_vllm"),
    ("dpm_status", "dpm"),
    ("ollama_10_status", "ollama_10"),
]


def create_tables(db: Database) -> None:
    import models.watchdog_models  # noqa: F401

    Base.metadata.create_all(db.engine)
    logger.info("Created watchdog management tables")


def seed_monitors(db: Database) -> None:
    with db.session() as session:
        for item in SEED_MONITORS:
            existing = session.query(WatchdogMonitor).filter_by(code=item["code"]).first()
            if existing:
                continue
            session.add(WatchdogMonitor(**item))
        session.commit()
    logger.info("Seeded default monitors")


def seed_notification_defaults(db: Database) -> None:
    with db.session() as session:
        settings_repo = SettingsRepository(session)
        settings_repo.ensure_defaults()
        if not session.query(WatchdogNotificationConfig).filter_by(monitor_id=None).first():
            session.add(
                WatchdogNotificationConfig(
                    monitor_id=None,
                    to_emails=[
                        "Sean_Chang@compal.com",
                        "Simpson_Huang@compal.com",
                        "Melody_Wu@compal.com",
                        "KellyK_Huang@compal.com",
                    ],
                    cc_emails=[],
                    bcc_emails=[],
                    escalation_enabled=False,
                    escalation_after_minutes=60,
                    escalation_to_emails=[],
                    escalation_cc_emails=[],
                    escalation_bcc_emails=[],
                    sender_email="GAD_notifier_dog@compal.com",
                    sender_password_env_key="WATCHDOG_SENDER_PASSWORD",
                )
            )
            session.commit()
    logger.info("Seeded global notification defaults")


def migrate_legacy_logs(db: Database, batch_size: int = 5000) -> None:
    inspector = inspect(db.engine)
    existing_tables = set(inspector.get_table_names())
    with db.session() as session:
        for legacy_table, code in LEGACY_TABLES:
            if legacy_table not in existing_tables:
                logger.warning("Legacy table %s not found, skip", legacy_table)
                continue
            monitor = session.query(WatchdogMonitor).filter_by(code=code).first()
            if not monitor:
                logger.warning("Monitor %s not found, skip migration for %s", code, legacy_table)
                continue
            already = session.query(WatchdogCheckLog).filter_by(monitor_id=monitor.id).count()
            if already > 0:
                logger.info("Monitor %s already has %s logs, skip %s", code, already, legacy_table)
                continue
            offset = 0
            migrated = 0
            while True:
                rows = session.execute(
                    text(
                        f"SELECT id, datetime, status FROM `{legacy_table}` "
                        f"ORDER BY id LIMIT :limit OFFSET :offset"
                    ),
                    {"limit": batch_size, "offset": offset},
                ).fetchall()
                if not rows:
                    break
                for row in rows:
                    status_val = str(row.status).lower() in {"true", "1", "ok", "success"}
                    session.add(
                        WatchdogCheckLog(
                            monitor_id=monitor.id,
                            checked_at=row.datetime or datetime.datetime.utcnow(),
                            is_ok=status_val,
                            response_time_ms=None,
                            error_message=None if status_val else "Legacy failure",
                            status_code=200 if status_val else 500,
                        )
                    )
                session.commit()
                migrated += len(rows)
                offset += batch_size
                logger.info("Migrated %s rows from %s (total %s)", len(rows), legacy_table, migrated)
            if migrated:
                last_log = (
                    session.query(WatchdogCheckLog)
                    .filter_by(monitor_id=monitor.id)
                    .order_by(WatchdogCheckLog.checked_at.desc())
                    .first()
                )
                if last_log:
                    monitor.last_status = last_log.is_ok
                    monitor.last_checked_at = last_log.checked_at
                    session.commit()
    logger.info("Legacy log migration completed")


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize watchdog DB and migrate legacy logs")
    parser.add_argument("--skip-migration", action="store_true")
    args = parser.parse_args()
    db = Database(MYSQL_URL)
    create_tables(db)
    seed_monitors(db)
    seed_notification_defaults(db)
    if not args.skip_migration:
        migrate_legacy_logs(db)


if __name__ == "__main__":
    main()
