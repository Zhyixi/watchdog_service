import sys, os
sys.path.extend(['.','..'])
from dotenv import load_dotenv
import os
import configparser
from common.utils import get_config_dir

ENV = os.getenv('ENV', 'prod')
if ENV == 'prod':
    load_dotenv(dotenv_path="/app/configs/.env.prod")
else:
    load_dotenv(dotenv_path="/app/configs/.env.dev")
HTTP_PROXY = os.getenv('http_proxy_')
HTTPS_PROXY = os.getenv('https_proxy_')
####################### database conected info ##################################
# Mysql
MYSQL_IP = os.getenv('MYSQL_IP')
MYSQL_USER = os.getenv('MYSQL_USER')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD')
MYSQL_PORT = os.getenv('MYSQL_PORT')
MYSQL_NAME = os.getenv('MYSQL_NAME')
MYSQL_URL=f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_IP}:{MYSQL_PORT}/{MYSQL_NAME}"
##########################################################################3
CONFIG_PATH = get_config_dir()
config = configparser.ConfigParser()
config.read(CONFIG_PATH)
# Project setting
project_root = "/app"
LOG_PATH = config.get('log_setting', 'LOG_PATH')
# API
BACKEND_IP = os.getenv('BACKEND_IP')
    