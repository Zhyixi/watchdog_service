# coding: utf-8
"""
Repositories module.
Created on Wed Apr 19 16:13:14 2023

@author: Sean Chang
"""
import sys
sys.path.extend(['.', '..'])
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import MetaData, Table, text, select
import pandas as pd
from sqlalchemy import Column, DateTime, Float, Integer, String, Table, MetaData, delete, text
from sqlalchemy.exc import SQLAlchemyError
import logging


class TableManagerRepository:
    def __init__(self, session_factory, engine, inspector, base):
        self._session_factory = session_factory
        self._engine = engine
        self._inspector = inspector
        self._base = base

    def drop_table(self, table_name: str):
        with self._session_factory() as session:
            try:
                session.execute(text(f"DROP TABLE IF EXISTS `{table_name}`"))
                session.commit()
            except SQLAlchemyError as e:
                session.rollback()
                raise RuntimeError(f"Failed to drop table {table_name}: {e}")
    
    def query_table(self, table_name: str) -> pd.DataFrame:
        metadata = MetaData()
        try:
            table = Table(table_name, metadata, autoload_with=self._engine)
            with self._session_factory() as session:
                try:
                    stmt = select(table)
                    result = session.execute(stmt)
                    rows = result.mappings().all()  # ✅ 把 Row 轉成 dict
                    df = pd.DataFrame(rows)
                    return df
                except SQLAlchemyError as e:
                    session.rollback()
                    raise RuntimeError(f"Failed to query table '{table_name}': {e}")
        except Exception as e:
            return pd.DataFrame()
    


    def delete_all(self, table_name: str):
        with self._session_factory() as session:
            try:
                table = Table(table_name, self._base.metadata, autoload_with=self._engine, extend_existing=True)
                delete_stmt = delete(table)
                session.execute(delete_stmt)
                session.commit()
            except Exception as e:
                session.rollback()
                raise RuntimeError(f"Failed to delete records in table '{table_name}': {e}")

    def _infer_sqlalchemy_type(self, pd_dtype):
        if pd_dtype == 'int64':
            return Integer
        elif pd_dtype == 'float64':
            return Float
        elif pd_dtype == 'object':
            return String(255)
        elif pd_dtype == 'datetime64[ns]':
            return DateTime
        else:
            raise ValueError(f"Unknown pandas dtype: {pd_dtype}")

    def create_table_if_not_exists(self, df: pd.DataFrame, table_name: str):
        tables = self._inspector.get_table_names()
        if table_name not in tables:
            attrs = {
                '__tablename__': table_name,
                '__table_args__': {'extend_existing': True},
                'id': Column(Integer, primary_key=True, autoincrement=True)
            }
            for column_name, dtype in df.dtypes.items():
                if column_name == 'id':
                    continue
                sqlalchemy_type = self._infer_sqlalchemy_type(dtype.name)
                attrs[column_name] = Column(sqlalchemy_type)
            Model = type(table_name, (self._base,), attrs)
            self._base.metadata.create_all(self._engine)
        else:
            metadata = MetaData()
            table = Table(table_name, metadata, autoload_with=self._engine)

            class ExistingTable(self._base):
                __table__ = table
            return ExistingTable
        return Model

    def replace_nan_with_none(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df.reset_index(drop=True, inplace=True)
        for column in df.columns:
            df[column] = df[column].apply(lambda x: None if pd.isna(x) else x)
        return df

    def insert_dataframe(self, df: pd.DataFrame, table_name: str):
        with self._session_factory() as session:
            Model = self.create_table_if_not_exists(df, table_name)
            df = self.replace_nan_with_none(df)
            df_dict = df.to_dict(orient="records")
            session.bulk_insert_mappings(Model, df_dict)
            session.commit()

    def execute_raw_sql(self, sql_query: str):
        with self._session_factory() as session:
            try:
                result = session.execute(text(sql_query))
                if result.returns_rows:
                    columns = result.keys()
                    df = pd.DataFrame(result.fetchall(), columns=columns)
                    return df
                else:
                    session.commit()
                    return result.rowcount
            except Exception as e:
                session.rollback()
                raise RuntimeError(f"Failed to execute raw SQL: {e}")
