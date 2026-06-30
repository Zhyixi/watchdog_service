# 開發模式：掛載 ./frontend 後由 entrypoint 啟動 Vite，改 code 即時生效
FROM node:20-alpine

WORKDIR /app

RUN apk add --no-cache bash

EXPOSE 8502

ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
