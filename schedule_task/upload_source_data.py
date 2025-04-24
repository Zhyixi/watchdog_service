import sys
import os
sys.path.append('.')
sys.path.append('..')
import configparser
from common.utils import get_config_dir
from common.db import DbConnector
import re
import pandas as pd
import tqdm, psutil
from common.log import CheckCumulativeProcess
from common.utils import send_inference_msg_to_slack, timing, convert_scientific_notation
import datetime
from dataset.curd import Creat_Tb_If_Not_Exist, Insert_db, Query_table
import warnings
import logging

warnings.filterwarnings("ignore")

# 設置顯示所有列
pd.set_option('display.max_columns', None)
# 設置顯示所有行
pd.set_option('display.max_rows', None)
CONFIG_PATH = get_config_dir()
def find_files(directory, pattern=None):
    def matches_pattern(file_name):
        return regex.search(file_name)
    found_files = []
    if pattern is None:
        pass
    else:
        regex = re.compile(pattern, re.IGNORECASE)
    
    for root, _, files in os.walk(directory):
        if pattern is None:
            found_files.extend(os.path.join(root, file) for file in files)
        else: 
            found_files.extend(os.path.join(root, file) for file in files if matches_pattern(file))
    return found_files

def convert_time(time_str):
    try:
        if isinstance(time_str, pd.Timestamp):
            return time_str
        elif isinstance(time_str, str):
            if '上午' in time_str or '下午' in time_str:
                time_str = time_str.replace('上午', 'AM').replace('下午', 'PM')
                return datetime.datetime.strptime(time_str, '%Y/%m/%d %p %I:%M:%S')
            else:
                return datetime.datetime.strptime(time_str, '%Y/%m/%d %H:%M:%S')
    except Exception as e:
        print(f"Error parsing date: {time_str}, Error: {e}")
        return None
    
def repair_data_preprocess(repair_df):
    '''
    1. 僅保留 Source_data 需使用欄位
    2. SN相關的欄位轉成str, 並刪去字尾的空白字元(strip)
    3. 轉換時間格式
    4. 新欄位
        - REPAIR_DATE、SHIFT(白夜班)
        - MODEL_NAME 前五碼(原始的MODEL_NAME儲存為MODEL_NAME_1)
        - KeyPartNo_Errcode_Location
    '''
    #---step1---
    fields = [
    "MO_TYPE", "PROCESS", "CUST_CODE", "PRODUCT", "SERIAL_NUMBER", "MO_NUMBER",
    "SHIPPING_SN", "RMA_NO", "MEN_NO", "MODEL_NAME", "KEY_PART_NO", "CUST_PART_NO",
    "STATE_FLAG", "TEST_LINE", "TEST_STATION", "TEST_GROUP", "TEST_TIME", "ERROR_CODE",
    "ERROR_DESC", "PIN_CODE", "REASON_DESC", "REASON_CODE", "COMPONENT", "COMPONENT_PN",
    "LOCATION", "LOCATION_DESC", "MATERIAL_TYPE", "TESTER", "DUTY_TYPE", "BRAND",
    "C_TYPE", "OLD_KEY_PART_SN", "REPAIR_STATION", "REPAIR_TIME", "REPAIRER", "REPAIRERNAME",
    "SUPPLIER", "DATE_CODE", "LOT_CODE", "PIN_ERROR_QTY", "ITEM_NO", "FINISH_FLAG",
    "TEST_SECTION", "IN_LINE_TIME"] # , "PRODUCT_DESC1"
    repair_df = repair_df[fields].copy()
    #---step2---
    for c in ['REPAIRER','SERIAL_NUMBER','MODEL_NAME','KEY_PART_NO','TEST_LINE','LOCATION','MATERIAL_TYPE']:
        repair_df[c]=repair_df[c].map(lambda x: str(x).strip())
    #---step3---
    for c in ['REPAIR_TIME','TEST_TIME']:
        repair_df[c] = repair_df[c].fillna('')
        repair_df[c] = repair_df[c].map(convert_time)
    #---step4---
    repair_df['REPAIR_DATE'] = repair_df['REPAIR_TIME'].map(lambda x: (x - datetime.timedelta(hours=8)).date())
    repair_df['SHIFT'] = repair_df['REPAIR_TIME'].map(lambda x: 'Day' if (x.hour>=8)&(x.hour<20) else 'Night')
    repair_df.rename(columns={'MODEL_NAME':'MODEL_NAME_1'},inplace=True)
    repair_df['MODEL_NAME'] = repair_df['MODEL_NAME_1'].map(lambda x: x[:5])
    # repair_df['KeyPartNo_Errcode_Location']= list(zip(repair_df['KEY_PART_NO'],repair_df['ERROR_CODE'], repair_df['LOCATION'] ))
    repair_df = repair_df[fields]
    return repair_df

def upload(is_online, logger=None):
    db_info = {}
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)
    table_name = config["tb_name"]["repair_data"]
    section = 'db_mysql_prod' if is_online else 'db_mysql_dev'
    db_info = {key: config[section][key] for key in config[section]}
    # ["/mnt/hdd/Repair/P3/A31SMT/FEEDBACK","/mnt/hdd/Repair/CD/A31SMT/FEEDBACK","/mnt/hdd/Repair/CTY/A31SMT/FEEDBACK"]
    dirs = ["/mnt/hdd/Repair/P3/A31SMT/DATA",
    "/mnt/hdd/Repair/CVC/A31SMT/DATA",
    "/mnt/hdd/Repair/CD/A31SMT/DATA",
    "/mnt/hdd/Repair/CTY/A31SMT/DATA"]  # ,"./dataset"
    csv_pattern = r'.*\.csv$'
    progress_bar = tqdm.tqdm(desc="update source data...", total=len(dirs))
    exist_file_log = Query_table(table_name="repair_data_file_log")
    exist_file_log.sort_values(by="file_name", ascending=False, inplace=True)
    exist_file_log = exist_file_log["file_name"].values
    if logger:
        logger.info(f"The latest data is {exist_file_log[0]}")
    df = pd.DataFrame()
    insert_filenames = []
    passes = []
    first_tag = False #  If set to True, it will rebuild the table.
    update_log = {'file_name':[], 'log':[]}
    # collect files
    process_files = []
    for dir in dirs:
        files = find_files(dir)
        for file in files:
            if file in exist_file_log or "copy" in file:
                continue
            process_files.append(file)
    pass
    for file in process_files:
        try:
            sub_df = pd.read_csv(file)
            sub_df.loc[:, 'LOCATION'] = sub_df['LOCATION'].fillna('')
            sub_df=sub_df[sub_df['LOCATION']!='']
            sub_df['ERROR_CODE'] = sub_df['ERROR_CODE'].map(lambda x:  convert_scientific_notation(x) )
            sub_df = repair_data_preprocess(sub_df)
            df = pd.concat(objs=[df, sub_df], axis=0, ignore_index=True)
            insert_filenames.append(file)
            passes.append('pass')
            df.fillna("", inplace=True)
            memory_usage = df.memory_usage(deep=True).sum()/ ((1024 ** 3))
            progress_bar.set_description_str(f"memory:{memory_usage}")
            if 1: #
                # if first_tag:
                #     cg_db.exe_sql(query=f"ALTER TABLE {table_name} ADD COLUMN id INT AUTO_INCREMENT PRIMARY KEY;")
                Creat_Tb_If_Not_Exist(df=df, table_name="repair_data")
                Insert_db(df=df, table_name="repair_data")
                Insert_db(df=pd.DataFrame({'file_name':insert_filenames, 'log':passes}), table_name="repair_data_file_log")
                df = pd.DataFrame()
                first_tag = False
                passes = []
                insert_filenames= []
        except Exception as e:
            Insert_db(df=pd.DataFrame({'file_name':[file], 'log':[f"{e}"[:255]]}), table_name="repair_data_file_log")
        progress_bar.update(1)
    progress_bar.close()


if __name__ == '__main__':
    upload(True)
    pass