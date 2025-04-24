mysql -h 172.17.0.1 -P 3306 -u root -p123456 CompalGenie

telnet 172.17.0.1 3307

python -m pip install -r python_env/requirements.txt
python -m pip freeze > python_env/requirements.txt
python main.py 1
