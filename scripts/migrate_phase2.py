"""Phase 2 schema migration for existing databases."""

from __future__ import annotations

import logging
import sys

sys.path.extend([".", ".."])

from sqlalchemy import inspect, text

from configs.config import MYSQL_URL
from database.database import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONITOR_COLUMNS = {
    "notify_on_recovery": "TINYINT(1) NOT NULL DEFAULT 1",
    "failure_threshold": "INT NOT NULL DEFAULT 2",
    "remind_interval_hours": "INT NOT NULL DEFAULT 8",
    "alert_state": "VARCHAR(16) NOT NULL DEFAULT 'ok'",
    "consecutive_failures": "INT NOT NULL DEFAULT 0",
    "alert_started_at": "DATETIME NULL",
    "last_owner_notified_at": "DATETIME NULL",
    "escalation_notified": "TINYINT(1) NOT NULL DEFAULT 0",
}

NOTIFICATION_COLUMNS = {
    "escalation_enabled": "TINYINT(1) NOT NULL DEFAULT 0",
    "escalation_after_minutes": "INT NOT NULL DEFAULT 60",
    "escalation_to_emails": "JSON NULL",
    "escalation_cc_emails": "JSON NULL",
    "escalation_bcc_emails": "JSON NULL",
}


def _add_columns(engine, table: str, columns: dict[str, str]) -> None:
    inspector = inspect(engine)
    if table not in inspector.get_table_names():
        logger.warning("Table %s not found, skip column migration", table)
        return
    existing = {col["name"] for col in inspector.get_columns(table)}
    with engine.begin() as conn:
        for name, ddl in columns.items():
            if name in existing:
                continue
            conn.execute(text(f"ALTER TABLE `{table}` ADD COLUMN `{name}` {ddl}"))
            logger.info("Added column %s.%s", table, name)
        if table == "watchdog_notification_configs":
            for json_col in ("escalation_to_emails", "escalation_cc_emails", "escalation_bcc_emails"):
                if json_col in existing:
                    continue
            conn.execute(text("UPDATE watchdog_notification_configs SET escalation_to_emails = JSON_ARRAY() WHERE escalation_to_emails IS NULL"))
            conn.execute(text("UPDATE watchdog_notification_configs SET escalation_cc_emails = JSON_ARRAY() WHERE escalation_cc_emails IS NULL"))
            conn.execute(text("UPDATE watchdog_notification_configs SET escalation_bcc_emails = JSON_ARRAY() WHERE escalation_bcc_emails IS NULL"))


def migrate() -> None:
    import models.watchdog_models  # noqa: F401

    db = Database(MYSQL_URL)
    db.create_database()
    _add_columns(db.engine, "watchdog_monitors", MONITOR_COLUMNS)
    _add_columns(db.engine, "watchdog_notification_configs", NOTIFICATION_COLUMNS)
    logger.info("Phase 2 migration completed")


if __name__ == "__main__":
    migrate()
