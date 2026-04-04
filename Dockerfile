# Root Dockerfile for deployable single-container deployment

# Build the frontend
FROM node:20-alpine AS frontend-build
WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend .
RUN npm run build

# Build the backend and include the frontend static bundle
FROM python:3.11-slim AS backend-build
WORKDIR /app

RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    redis-server \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY --from=frontend-build /frontend/dist ./backend/app/static

WORKDIR /app/backend
RUN mkdir -p /app/backend/uploads

EXPOSE 8000

COPY start.sh /app/start.sh
COPY start-web.sh /app/start-web.sh
COPY start-worker.sh /app/start-worker.sh
RUN chmod +x /app/start.sh /app/start-web.sh /app/start-worker.sh

CMD ["sh", "/app/start.sh"]
