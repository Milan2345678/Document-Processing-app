# Makefile for Document Processing System

.PHONY: help setup dev stop logs test clean docker-build docker-up docker-down

help:
	@echo "Document Processing System - Available Commands"
	@echo ""
	@echo "Setup & Installation:"
	@echo "  make setup          - Install dependencies locally"
	@echo "  make setup-backend  - Setup backend only"
	@echo "  make setup-frontend - Setup frontend only"
	@echo ""
	@echo "Development:"
	@echo "  make dev            - Start all services locally"
	@echo "  make dev-backend    - Start backend server"
	@echo "  make dev-frontend   - Start frontend dev server"
	@echo "  make dev-worker     - Start Celery worker"
	@echo ""
	@echo "Testing:"
	@echo "  make test           - Run all tests"
	@echo "  make test-backend   - Run backend tests"
	@echo "  make test-frontend  - Run frontend tests"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-up      - Start all services with Docker Compose"
	@echo "  make docker-down    - Stop all services"
	@echo "  make docker-logs    - View logs"
	@echo "  make docker-build   - Build images"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean          - Remove generated files"
	@echo "  make clean-docker   - Remove Docker containers and volumes"
	@echo ""
	@echo "Database:"
	@echo "  make db-init        - Initialize database"
	@echo "  make db-reset       - Reset database (clears data)"
	@echo ""

# Setup
setup: setup-backend setup-frontend

setup-backend:
	cd backend && python -m venv venv
	backend/venv/bin/pip install -r backend/requirements.txt
	@echo "Backend setup complete. Activate with: source backend/venv/bin/activate"

setup-frontend:
	cd frontend && npm install
	@echo "Frontend setup complete"

# Development
dev:
	@echo "Starting all services..."
	@echo "Make sure PostgreSQL and Redis are running!"
	@tmux new-session -d -s dev
	@tmux send-keys -t dev "cd backend && source venv/bin/activate && uvicorn app.main:app --reload" Enter
	@sleep 2
	@tmux new-window -t dev
	@tmux send-keys -t dev "cd backend && source venv/bin/activate && celery -A app.workers worker --loglevel=info" Enter
	@sleep 2
	@tmux new-window -t dev
	@tmux send-keys -t dev "cd frontend && npm run dev" Enter
	@echo "✅ Services started in tmux session 'dev'"
	@echo "   Frontend: http://localhost:3000"
	@echo "   Backend: http://localhost:8000"
	@echo "   Logs: tmux attach -t dev"

dev-backend:
	cd backend && \
	. venv/bin/activate && \
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

dev-worker:
	cd backend && \
	. venv/bin/activate && \
	celery -A app.workers worker --loglevel=info -c 4

# Testing
test: test-backend test-frontend

test-backend:
	cd backend && \
	. venv/bin/activate && \
	pytest tests/ -v --tb=short

test-frontend:
	cd frontend && npm run test

test-coverage:
	cd backend && \
	. venv/bin/activate && \
	pytest tests/ --cov=app --cov-report=html
	@echo "Coverage report generated: backend/htmlcov/index.html"

# Docker
docker-up:
	docker-compose up -d
	@echo "✅ All services started"
	@echo "   Frontend: http://localhost:3000"
	@echo "   Backend: http://localhost:8000"
	@echo "   Docs: http://localhost:8000/docs"

docker-down:
	docker-compose down
	@echo "✅ All services stopped"

docker-logs:
	docker-compose logs -f

docker-logs-backend:
	docker-compose logs -f backend

docker-logs-worker:
	docker-compose logs -f celery_worker

docker-build:
	docker-compose build

# Database
db-init:
	cd backend && \
	. venv/bin/activate && \
	python -c "from app.database import init_db; init_db()"
	@echo "✅ Database initialized"

db-reset:
	rm -f backend/test.db
	cd backend && \
	. venv/bin/activate && \
	python -c "from app.database import Base, engine; Base.metadata.drop_all(engine); Base.metadata.create_all(engine)"
	@echo "✅ Database reset"

# Monitoring
flower:
	cd backend && \
	. venv/bin/activate && \
	flower -A app.workers --port=5555

# Linting & Formatting
lint:
	cd backend && . venv/bin/activate && flake8 app/
	cd frontend && npm run lint

format:
	cd backend && . venv/bin/activate && black app/
	cd frontend && npm run format

# Cleanup
clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".DS_Store" -delete
	rm -rf backend/.pytest_cache backend/.coverage backend/htmlcov
	rm -rf frontend/dist frontend/.turbo
	@echo "✅ Cleaned up generated files"

clean-docker:
	docker-compose down -v
	docker system prune -f
	@echo "✅ Docker cleanup complete"

# Build & Deploy
build-backend:
	docker-compose -f docker-compose.yml build backend

build-frontend:
	docker-compose -f docker-compose.yml build frontend

build-all:
	docker-compose -f docker-compose.yml build

deploy:
	@echo "🚀 Deploying to production..."
	bash deploy.sh
	@echo "✅ Deployment complete"

# Health checks
health:
	@curl -s http://localhost:8000/health | jq .
	@echo ""
	@docker-compose ps

# Development utilities
docs:
	@echo "Opening API documentation..."
	open http://localhost:8000/docs || echo "Please visit http://localhost:8000/docs"

upload-test:
	curl -X POST "http://localhost:8000/documents/upload" \
	  -F "files=@sample-files/sample.txt"

list-jobs:
	curl -s "http://localhost:8000/documents" | jq .

stats:
	curl -s "http://localhost:8000/statistics" | jq .

.PHONY: help setup setup-backend setup-frontend dev dev-backend dev-frontend dev-worker \
        test test-backend test-frontend test-coverage \
        docker-up docker-down docker-logs docker-build \
        db-init db-reset flower lint format clean clean-docker \
        build-backend build-frontend build-all deploy health docs upload-test list-jobs stats
