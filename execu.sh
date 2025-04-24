#!/bin/bash

# 保存當前目錄
CURRENT_DIR=$(pwd)

# 進入 pyenv/bin/ 子目錄
cd "$CURRENT_DIR/pyenv/bin/"

# 啟動虛擬環境
source activate

# 返回原始目錄
cd "$CURRENT_DIR"

# 執行 main
nohup python main.py &

