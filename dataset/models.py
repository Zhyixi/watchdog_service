import pandas as pd
from sqlalchemy import Table, Column, Integer, String, Float, inspect, DateTime, Boolean, PrimaryKeyConstraint
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from dotenv import load_dotenv
import os
from dataset.database import Base, engine, Session
import datetime



class RepairDataFileLog(Base):
    __tablename__ = 'repair_data_file_log'
    file_name = Column(String(255), primary_key=True, nullable=False)
    log = Column(String(255), primary_key=False, nullable=True)



# class RepairData(Base):
#     __table__ = Table('repair_data', 
#                       Base.metadata, 
#                       Column('REPAIR_TIME', DateTime),
#                       autoload_with=engine)
#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         if isinstance(self.REPAIR_TIME, str):
#             self.REPAIR_TIME = datetime.datetime.strptime(self.REPAIR_TIME, '%Y-%m-%d %H:%M:%S') # 根據實際格式調整
    
# class RepairDataSchema(SQLAlchemyAutoSchema):
#     class Meta:
#         model = RepairData
#         load_instance = True
Base.metadata.create_all(engine)

