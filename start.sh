#!/usr/bin/env sh
set -e

echo "Starting Redis server..."
redis-server --port 6379 --loglevel warning &
REDIS_PID=$!
sleep 2

echo "Starting Celery worker..."
python -m celery -A app.celery_app worker --loglevel=info -c 2 &
CELERY_PID=$!

echo "Starting FastAPI..."
uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
