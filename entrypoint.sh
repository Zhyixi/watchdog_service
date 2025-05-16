#!/bin/bash

if [ "$ENV" == "prod" ]; then
    echo "生產環境..."
    cd fast_api_service
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
    cd ..
    wait
    # sleep infinity
    
elif [ "$ENV" == "dev" ]; then
    echo "開發環境..."
    sleep infinity
else
    echo "未知環境: $ENV"
fi

echo "All processes are done. Exiting."
