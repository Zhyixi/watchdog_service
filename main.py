import sys, os
sys.path.extend(['.', '..'])
import asyncio
import logging
from fastapi import FastAPI
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
from fastapi.middleware.cors import CORSMiddleware
from common.log import init_logging
import task
from contextlib import asynccontextmanager
import warnings
from sqlalchemy.exc import SAWarning
from containers import Container
from api.auth import router as auth_router
from api.monitors import router as monitors_router
from api.dashboard import router as dashboard_router
from api.incidents import router as incidents_router
from api.settings import router as settings_router

# 忽略 SQLAlchemy 的 SAWarning
warnings.filterwarnings("ignore", category=SAWarning)
logging.getLogger("httpx").setLevel(logging.WARNING)    # 若用 async 傳輸層
logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
logging.getLogger("elasticsearch").setLevel(logging.WARNING)
logging.getLogger("elasticsearch._async.transport").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)  # 有時會透過 urllib3
logging.getLogger("elasticsearch").setLevel(logging.WARNING)
# 關閉凍結模組錯誤訊息
os.environ["PYDEVD_DISABLE_FILE_VALIDATION"] = "1"

# 初始化日誌
name = 'watchdog_etl'
init_logging(f'{name}')
# 初始化 APScheduler 排程器
scheduler = AsyncIOScheduler()
# 任務執行成功或失敗的處理
def job_listener(event):
    if event.exception:
        logging.error(f"Job {event.job_id} failed: {event.exception}")
    else:
        logging.info(f"Job {event.job_id} executed successfully")

scheduler.add_listener(job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)


def _get_schedule_cron(db) -> str:
    from repositories.monitor_repository import SettingsRepository
    with db.session() as session:
        settings_repo = SettingsRepository(session)
        settings_repo.ensure_defaults()
        return settings_repo.get_global_settings()["default_schedule_cron"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    from services.auth_config import auth_status

    logging.info("Auth status: %s", auth_status())
    logging.info("Starting scheduler...")
    db = container.sql_db()
    import models.watchdog_models  # noqa: F401
    db.create_database()

    try:
        from scripts.init_db import create_tables, seed_monitors, seed_notification_defaults
        from scripts.migrate_phase2 import migrate as migrate_phase2

        create_tables(db)
        migrate_phase2()
        seed_monitors(db)
        seed_notification_defaults(db)
    except Exception:
        logging.exception("DB bootstrap failed")

    await task.run_scheduled_checks()
    scheduler.start()
    cron_minutes = _get_schedule_cron(db)
    scheduler.add_job(
        task.run_scheduled_checks,
        trigger='cron',
        minute=cron_minutes,
        id='watchdog_scheduled_checks',
        replace_existing=True,
    )
    logging.info("Scheduler started with cron minute=%s", cron_minutes)
    yield
    scheduler.shutdown()


app = FastAPI(title="watchdog",
                summary="Watchdog monitoring management API",
                lifespan=lifespan)
# TEST! DI 注入依賴
container = Container()
container.wire(modules=["task", "api.deps", "api.monitors", "api.dashboard", "api.settings"])
db = container.sql_db()
app.container = container

# CORS 設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8502",
        "http://127.0.0.1:8502",
        "*",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(auth_router, prefix=API_PREFIX)
app.include_router(monitors_router, prefix=API_PREFIX)
app.include_router(dashboard_router, prefix=API_PREFIX)
app.include_router(incidents_router, prefix=API_PREFIX)
app.include_router(settings_router, prefix=API_PREFIX)

# 測試排程任務
@app.get("/run-index")
async def run_index():
    asyncio.create_task(task.run_scheduled_checks())
    return {"message": "Index task started"}

# 啟動測試
@app.get("/ping")
async def ping():
    return {"message": "pong"}

# 使用 uvicorn 啟動
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
