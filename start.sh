#!/usr/bin/env sh
set -e

echo "Starting Document Processing App..."
python -m celery -A app.celery_app worker --loglevel=info -c 2 &
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
