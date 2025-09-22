import logging
from pathlib import Path
import sys, os
sys.path.extend(['.', '..'])
from common.utils import send_internal_email
from configs.config import ENV
import datetime, inspect
import pandas as pd
import tqdm
import re
import asyncio
from pathlib import Path
import shutil
import requests
from repositories.repositories import TableManagerRepository
from containers import Container

container = Container()
container.wire(modules=[__name__])

DPCT_URL_PROD = "http://10.129.148.55:44009/health"
PEFACA_URL_PROD = "http://10.129.128.25:43999/api/v1/common/check_backend"
DPM_URL_PROD = "http://10.109.35.11:44007/api/v1/common/check_backend"


to_emails = ["KellyK_Huang@compal.com", "Sean_Chang@compal.com", "Simpson_Huang@compal.com", "Melody_Wu@compal.com",]
cc_emails=["AlvinYC_Chen@compal.com"]
bcc_emails = []
sender_password="140B93e84!"
sender_email="Sean_Chang@compal.com"



async def check_backend_status(url, retries=3, delay=5):
    for attempt in range(1, retries + 1):
        try:
            response = await asyncio.to_thread(requests.get, url, timeout=5)
            response.raise_for_status()
            _ = response.json()
            return True
        except requests.exceptions.RequestException as e:
            logging.info(f"❌ Attempt {attempt} failed: {e}")
            if attempt < retries:
                await asyncio.sleep(delay)
            else:
                logging.info("❌ Failed to connect after 3 attempts.")
                return False

async def is_ollama_alive(url="http://10.109.35.10:11434/api/tags"):
    try:
        response = requests.get(url, timeout=3)
        response.raise_for_status()
        return True
    except requests.RequestException as e:
        print(f"❌ Ollama not responding: {e}")
        return False




async def test_task(table_manager: TableManagerRepository):
    current_function_name = inspect.currentframe().f_code.co_name
    now = datetime.datetime.now()
    logging.info("Testing Start!")
    # FACA
    faca_prod_status = await check_backend_status(PEFACA_URL_PROD)
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{faca_prod_status}"]}), table_name="pefaca_status")
    if not faca_prod_status:
        send_internal_email(
            subject=f"{now}: FACA 系統錯誤 prod",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
    # DPCT
    dpct_prod_status = await check_backend_status(DPCT_URL_PROD)
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{dpct_prod_status}"]}), table_name="dpct_status")
    if not dpct_prod_status:
        send_internal_email(
            subject=f"{now}: DPCT 系統錯誤 prod",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
    # DPM
    dpm_prod_status = await check_backend_status(DPM_URL_PROD)
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{dpm_prod_status}"]}), table_name="dpm_status")
    if not dpm_prod_status:
        send_internal_email(
            subject=f"{now}: DPM 系統錯誤 prod",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
        
    # 10.109.35.10 ollama
    ollama_10_status = await is_ollama_alive(url="http://10.109.35.10:11434/api/tags")
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{ollama_10_status}"]}), table_name="ollama_10_status")
    if not ollama_10_status:
        send_internal_email(
            subject=f"{now}: 10.109.35.10 prod ollama service warning",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
    
if __name__ == "__main__":
    asyncio.run(test_task())
