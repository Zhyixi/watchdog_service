#TEST ! 注入依賴
"""Containers module."""
import sys
sys.path.extend(['.','..'])
from configs.config import ENV, MYSQL_URL
from dependency_injector import containers, providers
from database.database import Database
from repositories.repositories import TableManagerRepository

# connection_string: str, default_database: str = "LLM"
# self.client = MongoClient(connection_string)  # 初始化連線池
# self.default_database = default_database  # 預設資料庫名稱

class Container(containers.DeclarativeContainer): # 定義宣告式容器
    # 註冊需要注入依賴的模組
    sql_db = providers.Singleton(Database, db_url=MYSQL_URL)
    table_manager_repository = providers.Factory(
    TableManagerRepository,
    session_factory=sql_db.provided.session,
    engine=sql_db.provided._engine,
    inspector=sql_db.provided._inspector,
    base=sql_db.provided._base)