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


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("Starting scheduler...")
    table_manager = container.table_manager_repository()
    await task.test_task(table_manager=table_manager)
    # 啟動排程
    scheduler.start()
    # scheduler.add_job(task.test_task, 'cron', hour=6, minute=0, second=0, kwargs={'table_manager': table_manager})
    scheduler.add_job(
        task.test_task,
        trigger='cron',
        minute='0,5,10,15,20,25,30,35,40,45,50,55',
        kwargs={'table_manager': table_manager}
    )
    logging.info("Scheduler started and job added.")
    yield
    scheduler.shutdown()


app = FastAPI(title="watchdog",
                summary="etl",
                lifespan=lifespan)
# TEST! DI 注入依賴
container = Container()
container.wire(modules=["task"])
db = container.sql_db()
db.create_database()
app.container = container
# CORS 設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 測試排程任務
@app.get("/run-index")
async def run_index():
    asyncio.create_task(task.test_task())
    return {"message": "Index task started"}

# 啟動測試
@app.get("/ping")
async def ping():
    return {"message": "pong"}

# 使用 uvicorn 啟動
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
