# Local Development Setup

Step-by-step guide for setting up the project locally.

## Prerequisites

### Required

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- Redis 7+
- Git

### Optional

- Docker & Docker Compose (recommended)
- Visual Studio Code
- Postman or Insomnia

## Quick Start (With Docker)

```bash
# Clone repository
git clone https://github.com/yourusername/document-processing-app.git
cd document-processing-app

# Start services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

Access at:

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## Local Development (Without Docker)

### 1. Database Setup

```bash
# PostgreSQL (macOS with Homebrew)
brew install postgresql@15
brew services start postgresql@15

# Create database
createdb -U postgres doc_processor

# Create user
psql -U postgres
CREATE USER doc_user WITH PASSWORD 'password';
ALTER ROLE doc_user CREATEDB;
GRANT ALL PRIVILEGES ON DATABASE doc_processor TO doc_user;
\q
```

### 2. Redis Setup

```bash
# macOS with Homebrew
brew install redis
brew services start redis

# Verify
redis-cli ping  # Should return "PONG"
```

### 3. Backend Setup

```bash
cd backend

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Copy environment
cp .env.example .env

# Install dependencies
pip install -r requirements.txt

# Initialize database
export PYTHONPATH=.
python -c "from app.database import init_db; init_db()"

# Run server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend should be running at http://localhost:8000

### 4. Celery Worker Setup (New Terminal)

```bash
cd backend
source venv/bin/activate

# Start worker
celery -A app.workers worker --loglevel=info -c 4
```

You should see: "celery@<hostname> ready to accept tasks"

### 5. Frontend Setup (New Terminal)

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend should be running at http://localhost:3000 or http://localhost:5173

## Development Workflow

### Making Changes

1. **Backend Changes**:
   - Edit files in `backend/app/`
   - Changes auto-reload with `--reload`
   - Check `http://localhost:8000/docs` for updated API

2. **Frontend Changes**:
   - Edit files in `frontend/src/`
   - Changes auto-reload with Vite
   - Check http://localhost:3000

3. **Worker Changes**:
   - Edit `backend/app/workers.py`
   - Restart worker process
   - Re-queue pending tasks

### Database Migrations

When updating models:

```bash
cd backend
python -c "from app.database import init_db; init_db()"
```

Or with Alembic (optional):

```bash
alembic revision --autogenerate -m "Add new field"
alembic upgrade head
```

## Testing

### Backend Tests

```bash
cd backend
source venv/bin/activate

# Run all tests
pytest tests/ -v

# Run specific test
pytest tests/test_api.py::test_health_check -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm run test

# Watch mode
npm run test:watch
```

## Debugging

### FastAPI Debugging

Add to `backend/app/main.py`:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@app.middleware("http")
async def log_requests(request, call_next):
    logger.debug(f"{request.method} {request.url}")
    response = await call_next(request)
    logger.debug(f"Response status: {response.status_code}")
    return response
```

### Celery Debugging

```bash
# View pending tasks
celery -A app.workers inspect pending

# View active tasks
celery -A app.workers inspect active

# View worker stats
celery -A app.workers inspect stats

# Real-time monitoring (requires flower)
pip install flower
flower -A app.workers --port=5555
```

Access Flower at http://localhost:5555

### Database Debugging

```bash
# Connect to PostgreSQL
psql -U doc_user -d doc_processor

# Check documents
SELECT id, job_id, status, progress FROM documents;

# Check events
SELECT * FROM processing_events WHERE job_id = 'job_abc123';
```

### Redis Debugging

```bash
# Connect to Redis
redis-cli

# View keys
KEYS *

# View specific key
GET "job:abc123:status"

# Monitor Pub/Sub
SUBSCRIBE document_processing
```

## Project Structure

```
document-processing-app/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app
│   │   ├── models.py         # DB models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── services.py       # Business logic
│   │   └── workers.py        # Celery tasks
│   ├── tests/
│   │   ├── test_api.py       # API tests
│   │   └── test_services.py  # Service tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/            # React pages
│   │   ├── components/       # React components
│   │   ├── services/         # API client
│   │   ├── hooks/            # Custom hooks
│   │   └── types.ts          # TypeScript types
│   └── package.json
└── README.md
```

## Common Issues

### Port Already in Use

```bash
# Find process using port
lsof -i :8000  # Frontend
lsof -i :3000  # Backend
lsof -i :5432  # Database
lsof -i :6379  # Redis

# Kill process
kill -9 <PID>
```

### Module Not Found

```bash
cd backend
export PYTHONPATH=.
python -c "from app.main import app"
```

### Database Connection Error

```bash
# Verify credentials in .env
cat .env

# Test connection
psql -U doc_user -d doc_processor -c "SELECT 1"
```

### Redis Connection Error

```bash
# Verify Redis is running
brew services list

# Test connection
redis-cli ping
```

### Celery Worker Not Picking Up Tasks

1. Check broker URL in `.env`
2. Verify Redis is running
3. Restart worker:

```bash
pkill -f "celery -A"
celery -A app.workers worker --loglevel=info
```

## Development Tips

### Use VS Code Extensions

- Python
- FastAPI
- REST Client
- Thunder Client

### Create Test Documents

```bash
# Sample text file
echo "Test document content" > sample.txt

# Sample PDF (requires reportlab)
pip install reportlab
python -c "
from reportlab.pdfgen import canvas
c = canvas.Canvas('sample.pdf')
c.drawString(100, 750, 'Test PDF Document')
c.save()
"
```

### Monitor Performance

```bash
# CPU/Memory usage
top -o %CPU

# Disk I/O
iostat -w 1

# Network connections
netstat -an | grep ESTABLISHED
```

### Code Formatting

```bash
# Frontend
cd frontend
npm run lint

# Backend
cd backend
pip install black flake8
black app/
flake8 app/
```

## IDE Setup

### VS Code

Create `.vscode/settings.json`:

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/backend/venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.pylintEnabled": false,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "[python]": {
    "editor.formatOnSave": true
  },
  "[typescript]": {
    "editor.formatOnSave": true,
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  }
}
```

Create `.vscode/launch.json`:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": ["app.main:app", "--reload"],
      "jinja": true,
      "cwd": "${workspaceFolder}/backend",
      "env": { "PYTHONPATH": "${workspaceFolder}/backend" }
    }
  ]
}
```

## Next Steps

1. Upload a test document via the UI
2. Check logs to see processing
3. Review extracted data in detail page
4. Export results as JSON/CSV
5. Explore API at /docs
6. Run tests with `pytest`
7. Check out monitoring with Flower

Happy coding! 🚀
