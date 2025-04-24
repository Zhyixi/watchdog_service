import sys, os
import datetime
import logging
import inspect
import subprocess
from schedule_task import upload_source_data

# 定义任务
def download_repair_source_data(logger, is_online):
    current_function_name = inspect.currentframe().f_code.co_name
    try:
        logger.info("run download_source_data.sh ...")
        result = subprocess.run(['schedule_task/download_source_data.sh'], capture_output=True, text=True)
        logger.info(result.stdout)
        logger.info(result.stderr)
        # 检查脚本的返回码
        if result.returncode == 0:
            logger.info(f"File download `{current_function_name}`: successfully")
        else:
            logger.info(f"File download failed with return code `{current_function_name}`")
        upload_source_data.upload(is_online, logger)
    except Exception as e:
        logger.error(f"Error occurred while executing task `{current_function_name}`: {e}")


    