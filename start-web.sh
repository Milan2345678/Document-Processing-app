#!/usr/bin/env sh
set -e

echo "Starting Document Processing Web Service..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
