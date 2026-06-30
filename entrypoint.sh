#!/bin/bash
set -e

cd /app
export PYTHONPATH=/app

if [ "$ENV" == "prod" ]; then
    echo "生產環境..."
    python scripts/init_db.py || true
    python scripts/migrate_phase2.py || true
    exec uvicorn main:app --host 0.0.0.0 --port 8000
elif [ "$ENV" == "dev" ]; then
    echo "開發環境..."
    python scripts/init_db.py --skip-migration || true
    python scripts/migrate_phase2.py || true
    exec uvicorn main:app --host 0.0.0.0 --port 8000 --reload \
        --reload-dir /app/api \
        --reload-dir /app/services \
        --reload-dir /app/models \
        --reload-dir /app/repositories \
        --reload-dir /app/schemas
else
    echo "未知環境: $ENV"
    exit 1
fi
