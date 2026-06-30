#!/bin/sh
cd /app

if [ ! -x node_modules/.bin/vite ]; then
  echo "Installing frontend dependencies (first start only)..."
  npm install --fetch-timeout=300000 --fetch-retries=5 || {
    echo "npm install failed. If network is slow, run npm install inside container once, then restart."
    exit 1
  }
fi

echo "Starting Vite dev server on :8502 ..."
exec npm run dev
