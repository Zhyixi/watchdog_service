from sqlalchemy.orm import Session
from datetime import datetime
from dataset.models import *
from sqlalchemy import func
import json
from fastapi.encoders import jsonable_encoder
from dataset.database import Session, Inspector, Base, engine

def infer_sqlalchemy_type(pd_dtype):
    """推斷 pandas dtype 對應的 SQLAlchemy type"""
    if pd_dtype == 'int64':
        return Integer
    elif pd_dtype == 'float64':
        return Float
    elif pd_dtype == 'object':
        return String(255)  # 指定 VARCHAR 的默認長度
    elif pd_dtype == 'datetime64[ns]':
        return DateTime
    else:
        raise ValueError(f"未知的 pandas dtype: {pd_dtype}")


def create_model_from_dataframe(df, table_name):
    """從 DataFrame 創建 SQLAlchemy ORM 模型"""
    if table_name in Base.metadata.tables:
        # 表已经存在，使用反射获取现有的表定义
        table = Base.metadata.tables[table_name]
        columns = table.columns.keys()
        attrs = {
            '__tablename__': table_name,
            '__table_args__': {'extend_existing': True},
        }
        for column_name in columns:
            column = table.columns[column_name]
            attrs[column_name] = column
        return type(table_name, (Base,), attrs)
    else:
        attrs = {
            '__tablename__': table_name,
            '__table_args__': {'extend_existing': True},
            'id': Column(Integer, primary_key=True, autoincrement=True)
        }
        for column_name, dtype in df.dtypes.items():
            sqlalchemy_type = infer_sqlalchemy_type(dtype.name)
            attrs[column_name] = Column(sqlalchemy_type)
        return type(table_name, (Base,), attrs)
# def get_repair_data(db: Session, start_time: datetime, end_time: datetime):
    # repair_data_instance = db.query(RepairData).filter(RepairData.__table__.c.REPAIR_TIME.between(start_time, end_time)).all()
    # # TEST
    # if 0:
    #     print("\nFiltered Data:")
    #     for data in repair_data_instance:
    #         print({
    #             'REPAIRERNAME': data.REPAIRERNAME,
    #             'REPAIRER': data.REPAIRER,
    #             'REPAIR_TIME': data.REPAIR_TIME,
    #             'SERIAL_NUMBER': data.SERIAL_NUMBER,
    #             'MODEL_NAME_1': data.MODEL_NAME_1,
    #             'KEY_PART_NO': data.KEY_PART_NO,
    #             'TEST_GROUP': data.TEST_GROUP,
    #             'TEST_TIME': data.TEST_TIME,
    #             'ERROR_CODE': data.ERROR_CODE,
    #             'ERROR_DESC': data.ERROR_DESC,
    #             'TEST_LINE': data.TEST_LINE,
    #             'LOCATION': data.LOCATION,
    #             'MATERIAL_TYPE': data.MATERIAL_TYPE,
    #             'REPAIR_DATE': data.REPAIR_DATE,
    #             'SHIFT': data.SHIFT,
    #             'MODEL_NAME': data.MODEL_NAME,
    #             'id': data.id
    #         })
    # repair_data_schema = RepairDataSchema(many=True)
    # repair_data_json = repair_data_schema.dump(repair_data_instance)
    # return repair_data_json


def Creat_Tb_If_Not_Exist(df, table_name):
    session = Session()
    tables = Inspector.get_table_names()
    if table_name not in tables:
        Model = create_model_from_dataframe(df, table_name)
        Base.metadata.create_all(engine)
        session.commit()
    else:
        pass
    session.close()
    return

def replace_nan_with_none(df):
    df = df.copy()
    df.reset_index(drop=True, inplace=True)
    for column in df.columns:
        if column == "PIN_ERROR_QTY":
            for i, ele in enumerate(df[column].values):
                if pd.isna(ele):
                    df.loc[i, column] = None
        else:
            df[column] = df[column].apply(lambda x: None if pd.isna(x) else x)
    return df

# 定义查询函数
def Query_table(table_name: str) -> pd.DataFrame:
    session = Session()
    try:
        table = Table(table_name, Base.metadata, autoload_with=engine, extend_existing=True)
        query = session.query(table)
        records = query.all()
        df = pd.DataFrame(records, columns = table.columns.keys())
        return df
    except Exception as e:
        print(f"An error occurred: {e}")
        return pd.DataFrame()
    finally:
        session.close()
def Insert_db(df, table_name):
    try:
        session = Session()
        Model = create_model_from_dataframe(df, table_name)
        df = replace_nan_with_none(df)
        df_dict = df.to_dict(orient="records")
        session.bulk_insert_mappings(Model, df_dict)
        session.commit()
        session.close()
    except Exception as e:
        raise AssertionError(e)
    