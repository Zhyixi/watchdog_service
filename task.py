import logging

from containers import Container
from repositories.monitor_repository import MonitorRepository, SettingsRepository
from services.monitor_executor import MonitorExecutor
from services.notification_service import NotificationService

container = Container()
container.wire(modules=[__name__])


async def run_scheduled_checks(table_manager=None):
    """Run all enabled monitors from DB configuration."""
    del table_manager  # legacy kwarg kept for scheduler compatibility
    db = container.sql_db()
    with db.session() as session:
        settings_repo = SettingsRepository(session)
        settings = settings_repo.get_global_settings()
        if not settings.get("global_enabled", True):
            logging.info("Global watchdog disabled, skip scheduled checks")
            return {"skipped": True}

        monitor_repo = MonitorRepository(session)
        executor = MonitorExecutor(monitor_repo, NotificationService(monitor_repo, settings_repo))
        results = await executor.run_all_enabled()
        logging.info("Scheduled checks completed: %s monitors", len(results))
        return {"checked": len(results), "results": results}


# Backward-compatible alias for scheduler / manual trigger
test_task = run_scheduled_checks
