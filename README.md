# Document Processing System

A production-style full-stack application for uploading documents, processing them asynchronously with Celery, tracking progress in real-time via WebSocket, reviewing extracted data, and exporting results.

## 🎯 Features

- ✅ **Multi-document upload** with drag-and-drop interface
- ✅ **Asynchronous processing** with Celery workers
- ✅ **Real-time progress tracking** via WebSocket
- ✅ **PostgreSQL persistence** for documents and processing events
- ✅ **Redis Pub/Sub** for event publishing
- ✅ **Review & edit extracted data** before finalization
- ✅ **Export results** as JSON or CSV
- ✅ **Retry mechanism** for failed jobs
- ✅ **Complete event audit trail**
- ✅ **Authentication-ready** JWT infrastructure
- ✅ **Docker Compose** for easy deployment
- ✅ **Comprehensive tests** and error handling

## 📋 Tech Stack

### Backend

- **FastAPI** - Modern Python web framework
- **SQLAlchemy** - ORM for database operations
- **PostgreSQL** - Relational database
- **Celery** - Distributed task queue
- **Redis** - Message broker and Pub/Sub
- **WebSocket** - Real-time progress tracking
- **Pydantic** - Data validation

### Frontend

- **React 18** - UI library
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Zustand** - State management
- **Vite** - Build tool
- **WebSocket API** - Real-time communication

### Infrastructure

- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose installed
- OR: Python 3.11+, Node.js 18+, PostgreSQL, Redis

### Option 1: Docker Compose (Recommended)

```bash
# Clone repository
git clone <your-repo>
cd document-processing-app

# Start all services
docker-compose up -d

# Wait for services to be healthy (~30 seconds)
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

### Option 1a: Single-container Docker deployment

If you want to deploy this repository as a single Docker service (for Render or another Docker host), a root-level `Dockerfile` is available.

```bash
docker build -t document-processing-app .
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql://user:password@host:5432/doc_processor \
  -e REDIS_URL=redis://host:6379/0 \
  -e CELERY_BROKER_URL=redis://host:6379/1 \
  -e CELERY_RESULT_BACKEND=redis://host:6379/1 \
  document-processing-app
```

The backend will serve the compiled frontend automatically from the single container.

### Option 2: Local Development

#### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Copy environment file
cp .env.example .env

# Install dependencies
pip install -r requirements.txt

# Initialize database
export PYTHONPATH=.
python -c "from app.database import init_db; init_db()"

# Start FastAPI server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Celery Worker Setup (New Terminal)

```bash
cd backend
source venv/bin/activate

# Start Celery worker
celery -A app.workers worker --loglevel=info -c 4
```

#### Frontend Setup (New Terminal)

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Make sure PostgreSQL and Redis are running before starting the backend!

## 📚 API Documentation

### Base URL

`http://localhost:8000`

### Endpoints

#### Health & Status

```
GET /health                    - Health check
GET /statistics               - Processing statistics
```

#### Document Management

```
POST /documents/upload        - Upload one or more documents
GET /documents                - List documents with filters
GET /documents/{id}           - Get document details
POST /documents/{id}/review   - Update reviewed data & finalize
POST /documents/{id}/retry    - Retry failed document
POST /documents/{id}/cancel   - Cancel processing
```

#### Progress & Events

```
WS /ws/progress/{job_id}     - WebSocket for real-time progress
GET /documents/{id}/events   - Get processing events
```

#### Export

```
GET /documents/{id}/export/{format}  - Export document (json/csv)
POST /documents/batch-export         - Export multiple documents
```

### Example: Upload Document

```bash
curl -X POST "http://localhost:8000/documents/upload" \
  -H "accept: application/json" \
  -F "files=@sample.pdf"
```

### Example: Get Document Details

```bash
curl "http://localhost:8000/documents/1"
```

### Interactive API Docs

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 🏗️ Architecture

### System Design

```
┌─────────────────────────────────────────────────────────────┐
│                      Frontend (React)                        │
│  • Upload Interface  • Dashboard  • Detail/Review  • Export  │
└────────────┬────────────────────────────────────────────────┘
             │
             ├──────────────────────┬──────────────────┬──────────────┐
             │                      │                  │              │
    ┌────────▼─────────┐  ┌─────────▼────────┐  ┌─────▼────────┐   │
    │   FastAPI API    │  │   PostgreSQL DB  │  │  Redis       │   │
    │                  │  │                  │  │              │   │
    │ • Upload         │  │ • Documents      │  │ • Broker     │   │
    │ • List           │  │ • Events         │  │ • Pub/Sub    │   │
    │ • Detail         │  │ • Audit log      │  │ • Cache      │   │
    │ • Review         │  │                  │  │              │   │
    │ • Export         │  │                  │  │              │   │
    └────────┬─────────┘  └──────────────────┘  └──────┬───────┘   │
             │                                          │            │
             └──────────────────────────┬───────────────┘            │
                                        │                            │
                            ┌───────────▼────────────┐               │
                            │  Celery Workers        │               │
                            │                        │               │
                            │ • Parse documents      │───────────────┘
                            │ • Extract fields       │
                            │ • Publish events       │
                            │ • Handle retries       │
                            │                        │
                            └────────────────────────┘
```

### Database Schema

**documents**

- id, job_id, original_filename, file_path, file_size, file_type
- status, progress, current_stage
- parsed_content, extracted_data, reviewed_data, finalized
- error_message, retry_count, max_retries
- created_at, updated_at, started_at, completed_at

**processing_events**

- id, job_id, event_type, stage, status
- details (JSON), timestamp

### Processing Pipeline

1. **Upload** → Document stored in DB, job enqueued
2. **Queue** → Task added to Celery broker (Redis)
3. **Processing** → Worker picks up task
   - Parse document (extract text)
   - Extract structured fields
   - Publish progress events via Redis Pub/Sub
4. **Storage** → Results stored in DB
5. **Review** (Optional) → User can edit extracted data
6. **Finalize** → Mark as finalized
7. **Export** → Download as JSON or CSV

### Real-time Updates

- Frontend connects to `/ws/progress/{job_id}` WebSocket
- Backend worker publishes events to Redis Pub/Sub
- Server listens to Pub/Sub and broadcasts via WebSocket
- Frontend updates UI in real-time

## 🔧 Configuration

### Environment Variables

Backend (.env):

```
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/doc_processor

# Redis
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1

# API
DEBUG=True
CORS_ORIGINS=http://localhost:3000

# JWT (optional)
JWT_SECRET_KEY=your-secret-key
```

Frontend (.env):

```
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

## 📝 Sample Files

Sample documents for testing are in `/sample-files/`:

- `sample.txt` - Plain text document
- `sample.pdf` - PDF file
- `sample.docx` - Word document

## 🧪 Testing

### Run Backend Tests

```bash
cd backend
pytest tests/ -v

# With coverage
pytest tests/ --cov=app
```

### Test Sample Workflow

```bash
# 1. Upload document
curl -X POST "http://localhost:8000/documents/upload" \
  -F "files=@sample-files/sample.txt"

# 2. Check status
curl "http://localhost:8000/documents/1"

# 3. Export result (when completed)
curl "http://localhost:8000/documents/1/export/json" > result.json
```

## 📊 Database Migrations

Initially, tables are created automatically by SQLAlchemy on startup. For production:

```bash
# Using Alembic (can add if needed)
alembic init migrations
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

## 🔐 Security Considerations

### Current Implementation

- Input validation with Pydantic
- File type/size restrictions
- CORS configuration
- SQL injection protection via SQLAlchemy ORM
- JWT infrastructure prepared

### For Production

- Enable authentication with JWT
- HTTPS/WSS only
- Database encryption
- Rate limiting
- Celery task signing
- Secret key management via vault
- Regular security audits

## 🚨 Error Handling & Retry Strategy

- **Failed jobs**: Automatic retry up to 3 times
- **Soft timeout**: 55 minutes per task
- **Hard timeout**: 1 hour per task
- **Event logging**: All events logged for audit trail
- **User feedback**: Error messages returned in API responses

## 📦 Deployment

### Docker Compose (Development/Staging)

```bash
docker-compose up -d
docker-compose logs -f
```

### Production Deployment (Suggested)

```bash
# Use environment-specific docker-compose files
docker-compose -f docker-compose.prod.yml up

# Scale workers
docker-compose up -d --scale celery_worker=3

# Health checks
docker-compose ps
```

### Kubernetes (Advanced)

See `k8s-manifests/` folder for Kubernetes deployments

## 🐛 Troubleshooting

### Backend won't start

```bash
# Check database connection
psql postgresql://user:password@localhost:5432/doc_processor

# Check Redis connection
redis-cli ping

# Check logs
docker-compose logs backend
```

### WebSocket not connecting

- Ensure backend is running: `curl http://localhost:8000/health`
- Check CORS configuration in `.env`
- Browser console for WebSocket errors

### Celery worker not processing

```bash
# Check Redis broker
redis-cli KEYS "*"

# Check worker logs
docker-compose logs celery_worker

# Check pending tasks
celery -A app.workers inspect pending
```

### Files not being processed

- Check file permissions in `uploads/` folder
- Verify file type in `ALLOWED_EXTENSIONS`
- Check logs for extraction errors

## 📈 Performance & Scaling

### Celery Worker Concurrency

- Default: 4 workers per container
- Adjust with `-c` flag: `celery -A app.workers worker -c 8`
- Monitor with Flower: `pip install flower && flower -A app.workers`

### Database Optimization

- Add indexes on `status`, `created_at`, `job_id`
- Archive old events periodically
- Use connection pooling (built-in with SQLAlchemy)

### Redis Optimization

- Monitor memory usage: `redis-cli INFO memory`
- Set TTL on keys to prevent buildup
- Use appropriate DB numbers for isolation

## 🔄 CI/CD Integration

### GitHub Actions Example

```yaml
name: Tests
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
      redis:
        image: redis:7
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: pytest tests/
```

##⚠️ Limitations & Future Improvements

### Current Limitations

- File storage is local filesystem (no cloud storage abstraction)
- No authentication/authorization implemented
- WebSocket doesn't handle reconnection automatically
- Single-machine deployment only
- No support for very large files (streaming)

### Future Improvements

- S3/Azure Storage abstraction
- User authentication with JWT
- WebSocket auto-reconnect
- Distributed file storage
- Advanced search (Elasticsearch)
- Event streaming (Kafka)
- Workflow engine (more complex processing chains)
- Mobile app support
- WebRTC for file transfer

## 📞 Support

For issues or questions:

1. Check logs: `docker-compose logs [service]`
2. Review API docs: `http://localhost:8000/docs`
3. Check sample files in `/sample-files/`
4. Review test files for usage examples

## 📄 License

MIT License - Feel free to use as reference or starting point.

## 🙏 Acknowledgments

Built using:

- FastAPI best practices
- React patterns
- Celery documentation
- PostgreSQL optimization guides
