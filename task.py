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

to_emails = ["Sean_Chang@compal.com"]
# "AlvinYC_Chen@compal.com"
# "Simpson_Huang@compal.com",
                # "Melody_Wu@compal.com",
                # "KellyK_Huang@compal.com"
cc_emails=["Sean_Chang@compal.com"]

bcc_emails = ["Sean_Chang@compal.com"]
sender_password="140B93e84!"
sender_email="Sean_Chang@compal.com"
async def check_backend_status(url):
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()  # 如果 status_code 非 2xx，會丟出例外
        data = response.json()
        return True
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to connect to backend: {e}")
        return False


async def vllm_test():
    url = "http://10.129.160.10:8080/v1/chat/completions"
    payload = {
        "model": "huggingface/hub/models--Qwen--Qwen3-8B/snapshots/9c925d64d72725edaf899c6cb9c377fd0709d9c5",  # 改成你部署的模型名稱
        "messages": [
            {"role": "user", "content": "Hello, are you alive? `Y` or `N`"}
        ],
        "max_tokens": 10
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code == 200:
            return True
        else:
            logging.info(f"⚠️ Unexpected status code: {resp.status_code}, body: {resp.text}")
            return False
            
    except Exception as e:
        logging.info("❌ Request failed:", e)
        return False




async def test_task(table_manager: TableManagerRepository):
    current_function_name = inspect.currentframe().f_code.co_name
    now = datetime.datetime.now()
    logging.info("Testing Start!")
    
    faca_vllm_service_stats = await vllm_test()
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{faca_vllm_service_stats}"]}), table_name="pefaca_vllm_status")
    if not faca_prod_status:
        send_internal_email(
            subject=f"{now}: faca_vllm_service_stats 系統錯誤(正式區)",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
    # FACA
    faca_prod_status = await check_backend_status(PEFACA_URL_PROD)
    table_manager.insert_dataframe(df=pd.DataFrame({"datetime":[now], "status":[f"{faca_prod_status}"]}), table_name="pefaca_status")
    if not faca_prod_status:
        send_internal_email(
            subject=f"{now}: FACA 系統錯誤(測試)",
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
            subject=f"{now}: DPCT 系統錯誤(測試)",
            body=f"請確認服務狀態",
            to_emails=to_emails,
            cc_emails=cc_emails,
            bcc_emails = bcc_emails,
            sender_email=sender_email,
            sender_password=sender_password
        )
    
    
    
    

    
if __name__ == "__main__":
    asyncio.run(test_task())