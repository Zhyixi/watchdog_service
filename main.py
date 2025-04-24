import sys
import time
import logging
import psutil
import subprocess
import pandas as pd
from datetime import datetime
import smtplib
from common.utils import send_py_error_msg_to_slack
from common.log import init_logging

init_logging("watch dog")

def send_email(from_='Sean_Chang@compal.com', to_addrs=["Sean_Chang@compal.com", "Simpson_Huang@compal.com","Melody_Wu@compal.com", "AlvinYC_Chen@compal.com", "KellyK_Huang@compal.com"], msg="Subject:10.109.35.168 GPU shutdown"):
    smtp=smtplib.SMTP('smtp.compal.com', 587)
    smtp.ehlo()
    smtp.starttls()
    smtp.login(from_,'140B93e82!')
    from_addr=from_
    for to_addr in to_addrs:
        try:
            status=smtp.sendmail(from_addr, to_addr, msg)#加密文件，避免私密信息被截取
            if status=={}:
                logging.info("郵件傳送成功!")
            else:
                logging.info("郵件傳送失敗!")
        except:
            pass
    smtp.quit()


def get_gpu_info():
    try:
        result = subprocess.run(['nvidia-smi', '--query-gpu=index,name,utilization.gpu,temperature.gpu,memory.total,memory.used,memory.free', '--format=csv,noheader,nounits'], stdout=subprocess.PIPE)
        gpu_info = result.stdout.decode('utf-8').strip().split('\n')
        for gpu in gpu_info:
            gpu_details = gpu.split(', ')
            gpu_id = gpu_details[0]
            gpu_name = gpu_details[1]
            utilization = gpu_details[2]
            temperature = gpu_details[3]
            mem_total = gpu_details[4]
            mem_used = gpu_details[5]
            mem_free = gpu_details[6]
            df = pd.DataFrame(data={"GPU_ID":[gpu_id],"GPU_Name":[gpu_name],"Utilization":[utilization],"Temperature":[temperature],
                                    "Memory Total":[mem_total],"Memory Used":[mem_used],"Memory Free":[mem_free]})
            return df
    except FileNotFoundError:
        logging.info("nvidia-smi is not installed or not in the system path.")
        send_email()
        send_py_error_msg_to_slack(py_name="10.109.35.168 watch dog", error_msg="GPU shut down",is_online=1)
        

def get_cpu_info():
    # 获取当前时间
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    # 获取 CPU 使用率
    cpu_usage = psutil.cpu_percent(interval=1)
    
    # 获取虚拟内存信息
    memory_info = psutil.virtual_memory()
    
    # 获取硬盘使用信息
    disk_usage = psutil.disk_usage('/')
    
    # 获取温度传感器信息（如果支持）
    sensors_temp = psutil.sensors_temperatures()
    nvme_temp = sensors_temp.get('nvme', [{'current': 'N/A'}])
    
    # 提取 NVMe 传感器信息
    nvme_temps = {f'NVMe Temp {idx+1} (°C)': temp.current for idx, temp in enumerate(nvme_temp)}

    # 创建 DataFrame
    data = {
        'Timestamp': current_time,
        'CPU Usage (%)': cpu_usage,
        'Memory Total (MB)': memory_info.total / 1024 ** 2,
        'Memory Used (MB)': memory_info.used / 1024 ** 2,
        'Memory Free (MB)': memory_info.free / 1024 ** 2,
        'Disk Total (GB)': disk_usage.total / 1024 ** 3,
        'Disk Used (GB)': disk_usage.used / 1024 ** 3,
        'Disk Free (GB)': disk_usage.free / 1024 ** 3
    }
    
    # 添加 NVMe 温度信息到数据字典
    data.update(nvme_temps)

    # 将字典转换为单行 DataFrame
    df = pd.DataFrame([data])
    
    return df

def save_to_csv(df, filename):
    # 如果文件存在则追加数据，否则创建新文件
    df.to_csv(filename, mode='a', header=not pd.io.common.file_exists(filename), index=False)

if __name__=='__main__':
    
    while True:
        gpu_df = get_gpu_info()
        cpu_df = get_cpu_info()
        # 合并 DataFrame
        combined_df = pd.concat([cpu_df, gpu_df], axis=1)
        logging.info(combined_df)
        # 生成每天的文件名
        date_str = datetime.now().strftime('%Y-%m-%d')
        filename = f'system_monitor_{date_str}.csv'
        # 保存到 CSV
        save_to_csv(combined_df, filename)
        time.sleep(60) # 监控频率