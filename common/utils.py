# coding: utf-8

import os, sys
from pathlib import Path
import glob, re
import json
import requests
from functools import wraps
import time
import logging
import traceback
import configparser
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

S_URL_OTHERS = 'https://hooks.slack.com/services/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'
S_URL_PROD_ERROR ='https://hooks.slack.com/services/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'
PROJECT_NAME = 'watch dog'


def need_proxy(is_online):
    CONFIG_PATH = get_config_dir()
    config = configparser.ConfigParser()
    config.read(CONFIG_PATH)
    config_name = 'proxy'
    bool_proxy = 'prod' if is_online else 'dev'
    proxy = config.get(config_name, bool_proxy)
    os.environ['http_proxy'] = f"{proxy}"
    os.environ['https_proxy'] = f"{proxy}"


def error_handler(*args, **kw):
    f = None
    if len(args) == 1 and __builtins__.callable(args[0]):
        f = args[0]
    if f:
        extra_msg = None # default value
    if not f:
        extra_msg = kw.get('extra_msg')
    
    def callable(f):
        @wraps(f)
        def wrap(*args, **kw):
            try:
                result = f(*args, **kw)
                return result
            except Exception as e:
                msg = traceback.format_exc()
                if extra_msg != None: msg += msg + 'extra_msg: ' + extra_msg
                py_name = sys.argv[0]
                logging.error(msg)
                saved_args = locals()
                is_online = saved_args['kw']['is_online']
                send_py_error_msg_to_slack(sys.argv[0],msg,is_online)
                raise
        return wrap
    return callable(f) if f else callable

def timing(f):
    @wraps(f)
    def wrap(*args, **kw):
        ts = time.time()
        result = f(*args, **kw)
        t = time.time()-ts
        logging.info(f'func:{f.__name__}: {t:.2f} sec')
        return result
    return wrap

def send_inference_msg_to_slack(msg , is_online):
    dict_headers = {'Content-type': 'application/json'}
    dict_payload = {"text": msg}
    json_payload = json.dumps(dict_payload)
    need_proxy(is_online)
    rtn = requests.post(S_URL_OTHERS, data=json_payload, headers=dict_headers)
    os.environ['http_proxy'] = '' 
    os.environ['https_proxy'] = ''
    
def send_py_error_msg_to_slack(py_name, error_msg,is_online):
    root = get_project_root()
    slack_template_path = os.path.join(root,'common','slack_message_layouts','slack_errorMsg_template.json')
    dict_headers = {'Content-type': 'application/json'}
    
    with open(slack_template_path) as json_file:
        dict_payload = json.load(json_file)
    dict_payload['blocks'][0]['text']['text'] += py_name
    dict_payload['blocks'][1]['text']['text'] = f"```{error_msg}```"
    json_payload = json.dumps(dict_payload)
    S_URL = S_URL_PROD_ERROR if is_online else S_URL_OTHERS
    need_proxy(is_online)
    rtn = requests.post(S_URL, data=json_payload, headers=dict_headers)
    os.environ['http_proxy'] = '' 
    os.environ['https_proxy'] = ''
    return rtn
    
def send_closedloop_msg_to_slack(py_name, msg_incons_count, msg_incons_err, msg_incons_sql, is_online):
    root = get_project_root()
    slack_template_path = os.path.join(root,'common','slack_message_layouts','slack_closedLoopMsg_template.json')
    dict_headers = {'Content-type': 'application/json'}
    
    with open(slack_template_path) as json_file:
        dict_payload = json.load(json_file)
    dict_payload['blocks'][0]['text']['text'] += py_name
    dict_payload['blocks'][1]['text']['text'] = f"```{msg_incons_count}```"
    dict_payload['blocks'][2]['text']['text'] = f"```{msg_incons_err}```"
    dict_payload['blocks'][3]['text']['text'] += f"```{msg_incons_sql}```"
    json_payload = json.dumps(dict_payload)
    need_proxy(is_online)
    rtn = requests.post(S_URL_OTHERS, data=json_payload, headers=dict_headers)
    os.environ['http_proxy'] = '' 
    os.environ['https_proxy'] = ''
    return rtn
        
# 取得project 根目錄
def get_project_root():
    return Path(__file__).parent.parent

# 取得config 檔案路徑
def get_config_dir():
    root = get_project_root()
    config_path = os.path.join(root,'configs','config.ini')
    return config_path

# 取得數據儲存目錄
def get_data_dir():
    current_directory = os.getcwd()
    current_directory = current_directory.split('/')
    data_dir = f'/mnt/hdd1/Data/{PROJECT_NAME}_prod' if 'smt_LFI_API_prod' in current_directory else f'/mnt/hdd1/Data/{PROJECT_NAME}_dev'
    return data_dir

# 清理目錄下檔案        
def clean_folder(path):
    if not os.path.exists(path):
        os.makedirs(path)
    else:
        files = glob.glob(f'{path}/*')
        for file in files:
            os.remove(file)        
# 轉換有包含非數字跟非英文字元的資訊
def convert_scientific_notation(input_str):
    input_str = str(input_str)
    
    pattern = re.compile(r'^[+-]?\d+(\.\d+)?[eE][+-]?\d+$')
    if bool(pattern.search(input_str)):
        input_number = float(input_str)
        input_str = '{:.0e}'.format(input_number)
        input_str = input_str.upper()
        input_str=input_str.replace('+','')
    return input_str






def send_internal_email(subject: str, body: str,
                        to_emails: list,
                        cc_emails: list = None,
                        bcc_emails: list = None,
                        smtp_server="10.110.15.79",
                        smtp_port=25,
                        sender_email="GAD_notifier@compal.com",
                        sender_password="你的密碼"):
    """
    寄送公司內部 email，支援 To / Cc / Bcc

    Args:
        subject (str): 信件主旨
        body (str): 信件內容（純文字）
        to_emails (list): 主收件人清單
        cc_emails (list): 副本收件人清單（可選）
        bcc_emails (list): 密件副本收件人清單（可選）
        smtp_server (str): SMTP 主機位址
        smtp_port (int): SMTP 埠號（預設 587）
        sender_email (str): 寄件人信箱
        sender_password (str): 寄件人密碼（公司 AD 密碼或 SMTP 密碼）
    """

    # 預設值處理
    cc_emails = cc_emails or []
    bcc_emails = bcc_emails or []

    # 建立郵件主體
    message = MIMEMultipart()
    message["From"] = sender_email
    message["To"] = ", ".join(to_emails)
    if cc_emails:
        message["Cc"] = ", ".join(cc_emails)
    message["Subject"] = subject
    message.attach(MIMEText(body, "plain"))

    # 總收件清單（To + Cc + Bcc）
    all_recipients = to_emails + cc_emails + bcc_emails

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            # server.login(sender_email, sender_password)
            server.sendmail(sender_email, all_recipients, message.as_string())
            logging.info("✅ 郵件成功寄出！")
            pass
    except Exception as e:
        logging.info(f"❌ 發信失敗：{e}")

    
