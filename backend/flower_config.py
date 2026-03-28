"""Flower configuration for Celery monitoring."""

import os

# Broker settings
broker_url = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/1')

# Flower settings
default_pool = 'solo'
enable_events = True
inspect_timeout = 5000

# Persistence
persistent = True
db = 'flower'

# Performance
max_tasks_in_memory = 10000
