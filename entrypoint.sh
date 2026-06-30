#!/bin/bash

if [ "$ENV" == "prod" ]; then
    echo "生產環境..."
    python scripts/init_db.py
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
elif [ "$ENV" == "dev" ]; then
    echo "開發環境..."
    python scripts/init_db.py --skip-migration
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
else
    echo "未知環境: $ENV"
    exit 1
fi
