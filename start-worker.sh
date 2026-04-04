#!/usr/bin/env sh
set -e

echo "Starting Document Processing Worker..."
exec python -m celery -A app.celery_app worker --loglevel=info -c 2
