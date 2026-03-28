# Quick Start Guide

Get the Document Processing System running in 5 minutes!

## 🚀 Fastest Way: Docker Compose

### Prerequisites

- Docker & Docker Compose installed
- ~5 minutes

### Steps

```bash
# 1. Clone and navigate
git clone <your-repo>
cd document-processing-app

# 2. Start everything
docker-compose up -d

# 3. Wait for health check
sleep 30
curl http://localhost:8000/health

# Done!
```

### Access the Application

- **Frontend**: http://localhost:3000
- **API Docs**: http://localhost:8000/docs
- **Swagger UI**: http://localhost:8000/docs

## 📝 Try It Out

### 1. Upload a Document

```bash
curl -X POST "http://localhost:8000/documents/upload" \
  -F "files=@sample-files/sample.txt"
```

Response includes `job_id`.

### 2. Watch Progress

- Open frontend: http://localhost:3000
- Go to Dashboard
- See real-time updates as document processes

### 3. Review Results

- Click on document in list
- See extracted data
- Edit if needed
- Click "Save & Finalize"

### 4. Export

- Click "Export JSON" or "Export CSV"
- Download your processed results

## 🛠️ Want to Develop?

### Using Makefile (Recommended)

```bash
# Install dependencies
make setup

# Start all services
make dev

# Run tests
make test

# View logs
make docker-logs
```

### Manual Commands

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Worker (new terminal)
cd backend
source venv/bin/activate
celery -A app.workers worker --loglevel=info

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

**Prerequisites for manual setup**:

- PostgreSQL running locally
- Redis running locally

## 📊 Architecture at a Glance

```
Frontend (React)
    ↓ (REST + WebSocket)
Backend (FastAPI)
    ↓ (Task Queue)
Redis (Broker)
    ↓
Celery Worker (Processing)
    ↓ (Event Stream)
Redis Pub/Sub
    ↓
WebSocket to Frontend
    ↓
Real-time Progress Display
```

## 🔑 Key Features

✅ **Upload multiple documents** - Drag and drop or browse  
✅ **Async processing** - Workers handle tasks in background  
✅ **Real-time progress** - WebSocket updates  
✅ **Live dashboard** - Filter, search, sort documents  
✅ **Review & edit** - Modify extracted data before exporting  
✅ **Export as JSON/CSV** - Download your results  
✅ **Retry failed jobs** - Automatic + manual retry  
✅ **Event audit trail** - See every step of processing

## 📚 Complete Guides

- **[Local Development](LOCAL_DEV.md)** - Detailed local setup
- **[System Architecture](ARCHITECTURE.md)** - How it all works
- **[Production Deployment](DEPLOYMENT.md)** - Kubernetes, AWS, etc.
- **[Main README](README.md)** - Full documentation

## ❓ Common Questions

### Will it work without Docker?

Yes! Follow [Local Development](LOCAL_DEV.md) to run locally.

### Can I scale this?

Yes! See [Deployment Guide](DEPLOYMENT.md) for Kubernetes setup.

### How do I add authentication?

JWT infrastructure is ready. Enable in `config.py` and add middleware.

### Can I change the processing logic?

Yes! Edit `backend/app/workers.py` in the `process_document` task.

### What file formats are supported?

PDF, DOCX, XLSX, TXT, DOC, XLS (50MB max, customizable)

### How many documents can it process?

Unlimited - scale workers horizontally!

## 🐛 Troubleshooting

### "Port already in use"

```bash
# Kill process using port
lsof -i :8000  # find PID
kill -9 <PID>
```

### "Cannot connect to database"

```bash
# Start PostgreSQL if using Docker
docker-compose up postgres -d
```

### "Celery worker not processing"

```bash
# Check Redis is running
redis-cli ping  # Should return PONG

# Check worker logs
docker-compose logs celery_worker
```

### "Frontend won't connect to backend"

```bash
# Check backend is running
curl http://localhost:8000/health

# Check browser console for errors
# Press F12 in browser
```

## 📞 Need Help?

1. Check logs: `docker-compose logs -f [service]`
2. Review [LOCAL_DEV](LOCAL_DEV.md) troubleshooting section
3. Check API docs: http://localhost:8000/docs
4. Look at sample files in `sample-files/`

## 🎯 Next Steps

1. **Explore the API** - Visit `/docs` endpoint
2. **Upload test files** - Try different formats
3. **Run tests** - `make test`
4. **Read the code** - Start with `backend/app/main.py`
5. **Modify processing** - Edit `backend/app/workers.py`
6. **Deploy** - Follow [DEPLOYMENT.md](DEPLOYMENT.md)

## 📝 Useful Commands

```bash
# View all running containers
docker-compose ps

# View logs for specific service
docker-compose logs -f backend

# Stop everything
docker-compose down

# Remove volumes (clean slate)
docker-compose down -v

# Rebuild images
docker-compose build

# Scale workers
docker-compose up -d --scale celery_worker=5

# Open database shell
docker-compose exec postgres psql -U user -d doc_processor

# Open Redis CLI
docker-compose exec redis redis-cli

# Run tests
docker-compose exec backend pytest tests/

# View API in browser
open http://localhost:8000/docs
```

## 📊 Example Workflow

```
1. User uploads PDF
   ↓
2. API saves file, creates job
   ↓
3. Celery task queued
   ↓
4. Worker picks up task
   ↓
5. Publishes: "parsing_started" (20%)
   ↓
6. Publishes: "parsing_completed" (40%)
   ↓
7. Publishes: "extraction_started" (50%)
   ↓
8. Publishes: "extraction_completed" (80%)
   ↓
9. Publishes: "job_completed" (100%)
   ↓
10. User sees results on dashboard
    ↓
11. User reviews extracted data
    ↓
12. User clicks "Save & Finalize"
    ↓
13. User exports as JSON/CSV
```

## 🚀 Production Ready

This system includes:

- ✅ Error handling & retries
- ✅ Database persistence
- ✅ Event audit trail
- ✅ Health checks
- ✅ Docker configuration
- ✅ Tests
- ✅ Comprehensive docs
- ✅ Security best practices (JWT-ready)
- ✅ Scalable architecture
- ✅ Kubernetes manifests

## Good luck! 🎉

If you have any questions, refer to the documentation or check the code comments.

**Happy coding!** 🚀
