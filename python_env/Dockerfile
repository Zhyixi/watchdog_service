# FROM nvidia/cuda:12.5.0-devel-ubuntu22.04
FROM ubuntu:22.04

# 设置 CUDA 环境变量
ENV LD_LIBRARY_PATH /usr/local/cuda/lib64:$LD_LIBRARY_PATH

# 设置非交互式前端，避免用户交互提示
ENV DEBIAN_FRONTEND=noninteractive

# 安装必要的软件和 Python 3.11
# 安裝 Python 3.11 相關
RUN apt-get update && apt-get install -y \
    software-properties-common \
    wget \
    vim \
    curl \
    nano \
    python3.11 \
    python3.11-venv \
    python3.11-dev \
    libpq-dev \
    unixodbc \
    unixodbc-dev \
    telnet \
    rsync \
    sshpass \
    mysql-client \
    openssh-client \
    iputils-ping \
    tzdata \
    locales \
    pkg-config \
    libcairo2-dev \
    && rm -rf /var/lib/apt/lists/*

# 設定 python 與 pip 為 Python 3.11 版（修正 pip3.11 錯誤）
# 安裝 pip，並確認 pip3.11 存在
RUN curl -sS https://bootstrap.pypa.io/get-pip.py | python3.11 && \
    python3.11 -m pip --version && \
    ln -sf /usr/bin/python3.11 /usr/bin/python && \
    ln -sf $(which pip3.11) /usr/bin/pip



RUN locale-gen en_US.UTF-8
ENV LANG en_US.UTF-8
ENV LANGUAGE en_US:en
ENV LC_ALL en_US.UTF-8

ENV TZ=Asia/Taipei

# 生成 SSH 密钥
RUN ssh-keygen -t rsa -b 4096 -f /root/.ssh/id_rsa -N ""

# 启动 SSH 代理并添加 SSH 密钥
RUN eval $(ssh-agent -s) && ssh-add /root/.ssh/id_rsa

# 配置 SSH 以禁用严格的主机密钥检查
RUN mkdir -p /root/.ssh && echo "Host *\n    StrictHostKeyChecking no" > /root/.ssh/config

# 使用 sshpass 复制 SSH 密钥到目标主机
RUN sshpass -p '123' ssh-copy-id -o StrictHostKeyChecking=no aauser@10.128.128.177

WORKDIR /app
COPY ./python_env/requirements.txt /app
RUN python3.11 -m pip install --no-cache-dir -r requirements.txt
