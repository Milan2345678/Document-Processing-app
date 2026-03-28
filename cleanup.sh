#!/bin/bash

# Stop all services
docker-compose down

# Remove volumes (to start fresh)
docker-compose down -v

echo "✅ All services stopped and volumes removed"
