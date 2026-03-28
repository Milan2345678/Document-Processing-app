# Document Processing Application - Setup & Troubleshooting Guide

## Project Overview

This is a production-style full-stack document processing application that allows users to upload documents, process them asynchronously with Celery workers, track progress in real-time via WebSocket, review extracted data, and export results.

### Key Features

- Multi-document upload with drag-and-drop interface
- Asynchronous processing with Celery workers
- Real-time progress tracking via WebSocket
- PostgreSQL persistence for documents and processing events
- Redis Pub/Sub for event publishing
- Review & edit extracted data before finalization
- Export results as JSON or CSV
- Retry mechanism for failed jobs
- Complete event audit trail
- Docker Compose for easy deployment

### Tech Stack

**Backend**: FastAPI, SQLAlchemy, PostgreSQL, Celery, Redis, WebSocket, Pydantic
**Frontend**: React 18, TypeScript, Tailwind CSS, Zustand, Vite
**Infrastructure**: Docker, Docker Compose

---

## Quick Start (Working Configuration)

### Prerequisites

- **Docker Desktop** with WSL2 enabled (Windows)
- **Git** for cloning repository

### Installation & Setup

1. **Clone the repository**

   ```bash
   git clone <your-repo>
   cd document-processing-app
   ```

2. **Start all services**

   ```bash
   docker-compose up -d
   ```

3. **Wait for services to be healthy** (~30-60 seconds)

   ```bash
   docker-compose ps
   ```

4. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Verification Commands

```bash
# Check all services are running
docker-compose ps

# View logs for any service
docker-compose logs [service-name]

# Stop all services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

---

## Issues Encountered & Solutions

During the initial setup process, several issues were encountered and resolved. Here's a comprehensive troubleshooting guide based on the problems faced:

### Issue 1: Docker Not Installed

**Problem**: Docker was not installed on the system.
**Solution**:

1. Download and install Docker Desktop from https://www.docker.com/products/docker-desktop
2. Enable WSL2 integration during installation
3. Restart system after installation
4. Verify installation: `docker --version`

### Issue 2: Incorrect Dockerfile COPY Paths

**Problem**: Backend and frontend Dockerfiles had incorrect file paths in COPY commands.
**Original Issues**:

- Backend Dockerfile: `COPY requirements.txt .` and `COPY . .` failed because files weren't in the correct build context
- Frontend Dockerfile: Similar path issues with package.json and source files

**Solutions Applied**:

```dockerfile
# backend/Dockerfile - Fixed
FROM python:3.11-slim
WORKDIR /app
# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*
# Copy requirements first (for better caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Copy application code
COPY . .
```

```dockerfile
# frontend/Dockerfile - Fixed
FROM node:20-alpine
WORKDIR /app
# Copy package files first
COPY package*.json ./
RUN npm ci
# Copy source code
COPY . .
RUN npm run build
```

### Issue 3: Python Dependency Conflicts

**Problem**: `aioredis` version 2.0.1 was incompatible with Python 3.11.
**Solution**: Downgraded aioredis to version 1.3.1 in `backend/requirements.txt`:

```
aioredis==1.3.1
```

### Issue 4: CORS Configuration Issues

**Problem**: CORS origins were not being parsed correctly from environment variables.
**Solution**: Modified `backend/app/config.py` to use property-based parsing:

```python
class Settings(BaseSettings):
    cors_origins_str: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins_str.split(",")]
```

### Issue 5: Frontend Build Failures

**Problem**: Multiple TypeScript and build configuration issues.
**Solutions Applied**:

1. **TypeScript Errors**: Fixed type annotations and imports in various files
2. **PostCSS Configuration**: Converted from CommonJS to ESM format in `frontend/postcss.config.js`:

   ```javascript
   export default {
     plugins: {
       tailwindcss: {},
       autoprefixer: {},
     },
   };
   ```

3. **TypeScript Configuration**: Updated `frontend/tsconfig.json` to disable unused checks and add Vite types
4. **Package Lock Issues**: Regenerated `package-lock.json` by running `npm install`

### Issue 6: Backend Health Check Failures

**Problem**: Health check was failing because `curl` was not installed in the backend container.
**Solution**: Added `curl` to the system dependencies in `backend/Dockerfile`:

```dockerfile
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*
```

### Issue 7: Docker Compose Version Warning

**Problem**: Obsolete `version` field in `docker-compose.yml` causing warnings.
**Solution**: Removed the version field as it's no longer required in modern Docker Compose.

---

## Project Structure

```
document-processing-app/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── main.py            # FastAPI application
│   │   ├── config.py          # Configuration settings
│   │   ├── database.py        # Database models & connection
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic schemas
│   │   ├── services.py        # Business logic
│   │   ├── workers.py         # Celery tasks
│   │   ├── redis_client.py    # Redis utilities
│   │   └── celery_app.py      # Celery configuration
│   ├── tests/                 # Backend tests
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile             # Backend container
│   └── Dockerfile.worker      # Celery worker container
├── frontend/                  # React frontend
│   ├── src/
│   │   ├── App.tsx           # Main React app
│   │   ├── types.ts          # TypeScript interfaces
│   │   ├── services/
│   │   │   └── api.ts        # API client
│   │   ├── hooks/
│   │   │   └── useWebSocket.ts # WebSocket hook
│   │   ├── pages/            # React pages
│   │   └── store/            # Zustand state management
│   ├── package.json          # Node dependencies
│   ├── Dockerfile            # Frontend container
│   └── various config files
├── sample-files/             # Test documents
├── docker-compose.yml        # Multi-container setup
└── various documentation files
```

---

## Architecture & Data Flow

### System Components

1. **Frontend (React)**: User interface for uploads, monitoring, and data review
2. **Backend (FastAPI)**: REST API for document management and WebSocket connections
3. **Database (PostgreSQL)**: Persistent storage for documents and events
4. **Redis**: Message broker for Celery and Pub/Sub for real-time updates
5. **Celery Workers**: Asynchronous document processing

### Processing Pipeline

1. **Upload** → Document stored in DB, job enqueued in Redis
2. **Queue** → Celery worker picks up task
3. **Processing** → Parse document, extract data, publish progress events
4. **Storage** → Results stored in PostgreSQL
5. **Real-time Updates** → WebSocket broadcasts progress to frontend
6. **Review** → User can edit extracted data before finalization
7. **Export** → Download results as JSON/CSV

### Database Schema

- **documents**: Document metadata, status, extracted data
- **processing_events**: Audit trail of all processing events

---

## Development & Maintenance

### Environment Variables

**Backend (.env)**:

```
DATABASE_URL=postgresql://user:password@postgres:5432/doc_processor
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/1
DEBUG=True
CORS_ORIGINS_STR=http://localhost:3000,http://localhost:5173
```

**Frontend (.env)**:

```
VITE_API_URL=http://backend:8000
VITE_WS_URL=ws://backend:8000
```

### Common Maintenance Tasks

1. **Update Dependencies**:

   ```bash
   # Backend
   cd backend && pip install -r requirements.txt --upgrade

   # Frontend
   cd frontend && npm update
   ```

2. **Database Migrations**:

   ```bash
   # Currently handled automatically by SQLAlchemy
   # For production, consider Alembic
   ```

3. **Monitor Services**:

   ```bash
   docker-compose logs -f [service]
   docker-compose ps
   ```

4. **Scale Workers**:
   ```bash
   docker-compose up -d --scale celery_worker=3
   ```

### Testing

```bash
# Backend tests
cd backend && pytest tests/ -v

# Manual testing with sample files
curl -X POST "http://localhost:8000/documents/upload" \
  -F "files=@sample-files/sample.txt"
```

---

## Troubleshooting Guide

### Service Won't Start

```bash
# Check service status
docker-compose ps

# View specific service logs
docker-compose logs backend
docker-compose logs frontend

# Check resource usage
docker stats
```

### Database Connection Issues

```bash
# Check PostgreSQL logs
docker-compose logs postgres

# Test connection
docker-compose exec postgres psql -U user -d doc_processor
```

### Redis Connection Issues

```bash
# Check Redis status
docker-compose exec redis redis-cli ping

# View Redis logs
docker-compose logs redis
```

### WebSocket Not Working

```bash
# Check backend health
curl http://localhost:8000/health

# Check CORS settings in backend logs
docker-compose logs backend | grep CORS

# Verify frontend environment variables
docker-compose exec frontend env | grep VITE
```

### File Upload Issues

```bash
# Check upload directory permissions
docker-compose exec backend ls -la /app/uploads

# Verify file size limits in logs
docker-compose logs backend | grep "file.*size"
```

### Performance Issues

```bash
# Monitor Celery workers
docker-compose logs celery_worker

# Check Redis memory usage
docker-compose exec redis redis-cli INFO memory

# Scale workers if needed
docker-compose up -d --scale celery_worker=8
```

---

## API Reference

### Key Endpoints

- `GET /health` - Health check
- `POST /documents/upload` - Upload documents
- `GET /documents` - List documents
- `GET /documents/{id}` - Get document details
- `WS /ws/progress/{job_id}` - Real-time progress
- `GET /documents/{id}/export/{format}` - Export results

### Interactive Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

---

## Security & Production Considerations

### Current Security Measures

- Input validation with Pydantic
- File type/size restrictions
- CORS configuration
- SQL injection protection via SQLAlchemy

### Production Requirements

- JWT authentication
- HTTPS/WSS only
- Database encryption
- Rate limiting
- Secret key management
- Regular security audits

---

## Support & Resources

### Getting Help

1. Check service logs: `docker-compose logs [service]`
2. Review API documentation: http://localhost:8000/docs
3. Test with sample files in `/sample-files/`
4. Check test files for usage examples

### Useful Commands

```bash
# Full system restart
docker-compose down && docker-compose up -d

# Clean rebuild
docker-compose down && docker-compose build --no-cache && docker-compose up -d

# View all logs
docker-compose logs -f

# Enter container shell
docker-compose exec backend bash
```

---

## Summary of Changes Made

The following critical fixes were applied to make the application functional:

1. **Docker Installation**: Set up Docker Desktop with WSL2
2. **Backend Dockerfile**: Fixed COPY paths, added curl for health checks
3. **Frontend Dockerfile**: Fixed COPY paths for proper build context
4. **Dependencies**: Downgraded aioredis to compatible version
5. **Configuration**: Fixed CORS parsing in config.py
6. **Frontend Build**: Resolved TypeScript errors, PostCSS ESM config, package lock issues
7. **Docker Compose**: Removed obsolete version field

The application is now fully operational with all services running and communicating properly.</content>
<parameter name="filePath">c:\tmp\document-processing-app\SETUP_GUIDE.md
