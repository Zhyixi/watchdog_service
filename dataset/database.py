from sqlalchemy import create_engine, MetaData, Table, inspect
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import os

ENV = os.getenv('ENV', 'prod')
if ENV == 'prod':
    load_dotenv(dotenv_path="/app/config/.env.prod")
else:
    load_dotenv(dotenv_path="/app/config/.env.dev")
DATABASE_URL = os.getenv('DATABASE_URL')
engine = create_engine(DATABASE_URL, echo=True)
metadata = MetaData()
Base = declarative_base(metadata=metadata)
Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Inspector = inspect(engine)