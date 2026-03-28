#!/bin/bash

# Production deployment script

echo "🚀 Deploying Document Processing System..."

# Check for production environment file
if [ ! -f "docker-compose.prod.yml" ]; then
    echo "Creating docker-compose.prod.yml from template..."
    cp docker-compose.yml docker-compose.prod.yml
fi

# Build images
echo "🔨 Building images..."
docker-compose -f docker-compose.prod.yml build --no-cache

# Start services
echo "📦 Starting services..."
docker-compose -f docker-compose.prod.yml up -d

# Scale workers
echo "⚙️  Scaling Celery workers..."
docker-compose -f docker-compose.prod.yml up -d --scale celery_worker=3

# Health check
echo "🏥 Checking service health..."
sleep 10

if curl -s http://localhost:8000/health > /dev/null; then
    echo "✅ Deployment successful!"
    echo ""
    echo "📍 Access at:"
    echo "   Frontend: http://localhost:3000"
    echo "   Backend: http://localhost:8000"
else
    echo "❌ Deployment failed. Check logs:"
    docker-compose -f docker-compose.prod.yml logs
    exit 1
fi
