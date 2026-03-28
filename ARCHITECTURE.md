# System Architecture

## Overview

This document provides a detailed technical overview of the Document Processing System's architecture.

## System Components

### 1. Frontend Application (React + TypeScript)

**Location**: `frontend/`

**Technology Stack**:

- React 18 for UI
- TypeScript for type safety
- Tailwind CSS for styling
- Zustand for state management
- Vite for bundling

**Key Features**:

- **Upload Interface**: Drag-and-drop or file selection
- **Dashboard**: Real-time status overview
- **Detail Page**: Document processing and review
- **Export**: JSON/CSV download

**Responsibilities**:

- Render UI components
- Handle user interactions
- Communicate with backend via REST API
- Display real-time progress via WebSocket
- Manage local state with Zustand store

### 2. FastAPI Backend

**Location**: `backend/app/`

**Structure**:

```
app/
├── main.py           # FastAPI app entry point, routes
├── config.py         # Configuration management
├── database.py       # Database setup and session management
├── models.py         # SQLAlchemy models
├── schemas.py        # Pydantic request/response schemas
├── services.py       # Business logic
├── workers.py        # Celery task definitions
├── celery_app.py    # Celery configuration
├── redis_client.py  # Redis operations
└── __init__.py
```

**Key Endpoints**:

- `POST /documents/upload` - Accept file uploads
- `GET /documents` - List with filters
- `GET /documents/{id}` - Detail view
- `POST /documents/{id}/review` - Submit reviewed data
- `WS /ws/progress/{job_id}` - Progress streaming
- `GET /documents/{id}/export/{format}` - Export results

**Request/Response Flow**:

```
Client Request
    ↓
FastAPI Route Handler
    ↓
Service Layer (Business Logic)
    ↓
Database Query / Celery Task
    ↓
Response back to Client
```

### 3. PostgreSQL Database

**Location**: Managed by Docker

**Key Tables**:

#### documents

- Primary metadata storage
- Fields: job_id, filename, status, progress
- Stores extracted_data and reviewed_data as JSON
- Tracks processing lifecycle

#### processing_events

- Audit trail of all processing events
- Links to documents via job_id
- Enables event replay and debugging

**Indexes**:

- `documents.job_id` - Fast job lookup
- `documents.status` - Filtering by status
- `documents.created_at` - Sorting and filtering
- `processing_events.job_id` - Event retrieval

### 4. Celery Workers

**Location**: `backend/app/workers.py`

**Architecture**:

```
Enqueue Task
    ↓
Redis Broker (Job Queue)
    ↓
Celery Worker Pool
    ↓
Task Execution
    ↓
Publish Events → Redis Pub/Sub
    ↓
Server Broadcasts → WebSocket Clients
```

**Tasks**:

- `process_document` - Main processing task
- `retry_document_processing` - Retry failed jobs

**Processing Pipeline**:

1. Document received, status = QUEUED
2. Worker fetches task from broker
3. Status updated to PROCESSING
4. Parse document (extract text)
5. Extract structured fields
6. Publish progress events
7. Store results in database
8. Mark as COMPLETED or FAILED

**Event Flow**:

```
Worker          Redis Pub/Sub       FastAPI Server      WebSocket Client
  |                  |                   |                    |
  +--publish event-->+                   |                    |
                     +--subscribe event->+                    |
                                         +--broadcast via WS->+
```

### 5. Redis

**Role**: Message broker and Pub/Sub

**Databases**:

- **DB 0**: Cache and general storage
- **DB 1**: Celery broker and results

**Key Operations**:

- Celery task broker
- Progress event Pub/Sub
- Job status caching
- Results backend

### 6. WebSocket Communication

**Connection URL**: `ws://localhost:8000/ws/progress/{job_id}`

**Message Format**:

```json
{
  "job_id": "job_abc123",
  "event_type": "document_parsing_completed",
  "stage": "parsing",
  "progress": 40.0,
  "status": "processing",
  "timestamp": "2024-03-25T10:30:45.123456",
  "details": {}
}
```

**Server-Side Pub/Sub Listener**:

```
Redis Pub/Sub → Server Listener → WebSocket Manager → Connected Clients
```

## Data Flow Diagrams

### Upload to Export Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                      USER INTERACTION                            │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Upload File
          ↓
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                              │
│  • Validates file                                               │
│  • Shows upload progress                                        │
│  • Sends to API                                                 │
└─────────────────────────────────────────────────────────────────┘
          ↓
    HTTP POST /documents/upload
          ↓
┌─────────────────────────────────────────────────────────────────┐
│                  BACKEND API (FastAPI)                           │
│  • Validate file                                                │
│  • Save to filesystem                                           │
│  • Create Document record → DB                                  │
│  • Enqueue to Celery                                            │
│  • Return response                                              │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Task enqueued
          ↓
┌─────────────────────────────────────────────────────────────────┐
│                 REDIS BROKER (Queue)                             │
│  • Stores task message                                          │
│  • Waits for worker pickup                                      │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Worker available
          ↓
┌─────────────────────────────────────────────────────────────────┐
│              CELERY WORKER (Background)                          │
│  • Parse document (extract text)                                │
│  • Extract fields                                               │
│  • Publish progress events                                      │
│  • Store results in DB                                          │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Publish events
          ↓
┌─────────────────────────────────────────────────────────────────┐
│            REDIS PUB/SUB (Event Stream)                          │
│  • Stores events for subscribers                                │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Server receives events
          ↓
┌─────────────────────────────────────────────────────────────────┐
│            FASTAPI SERVER (Listener)                             │
│  • Listens to Pub/Sub                                           │
│  • Broadcasts via WebSocket                                     │
└─────────────────────────────────────────────────────────────────┘
          ↓
    WebSocket message
          ↓
┌─────────────────────────────────────────────────────────────────┐
│              FRONTEND (WebSocket Client)                         │
│  • Receives progress events                                     │
│  • Updates UI in real-time                                      │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Document complete
          ↓
┌─────────────────────────────────────────────────────────────────┐
│        USER REVIEWS & FINALIZES                                 │
└─────────────────────────────────────────────────────────────────┘
          ↓
    Export
          ↓
┌─────────────────────────────────────────────────────────────────┐
│           EXPORT HANDLER                                         │
│  • Fetch from DB                                                │
│  • Format (JSON/CSV)                                            │
│  • Download                                                     │
└─────────────────────────────────────────────────────────────────┘
```

## Scalability Considerations

### Horizontal Scaling

1. **Multiple Celery Workers**:

   ```bash
   docker-compose up -d --scale celery_worker=5
   ```

   - Each worker processes tasks independently
   - Load balanced by Redis broker

2. **Database Replication**:
   - PostgreSQL can be replicated for read scaling
   - Connection pooling handles concurrent connections

3. **Redis Clustering**:
   - Use Redis Cluster for high availability
   - Sharding across multiple instances

### Vertical Scaling

1. **Worker Concurrency**:
   - Adjust with `-c` flag: `celery -A app.workers worker -c 8`
   - CPU-bound vs I/O-bound tuning

2. **Database Connection Pool**:
   - Configured in SQLAlchemy
   - Adjust pool_size and max_overflow

3. **FastAPI Worker Processes**:
   - Use Gunicorn with multiple workers
   - Reverse proxy with Nginx for load balancing

## Error Handling & Resilience

### Retry Strategy

1. **Automatic Retries**:
   - Failed jobs retry up to 3 times
   - Exponential backoff before retry
   - User can trigger manual retry

2. **Timeout Handling**:
   - Soft timeout: 55 minutes (signal to terminate gracefully)
   - Hard timeout: 1 hour (force kill)

3. **Task Acknowledgment**:
   - `task_acks_late=True` ensures task is not lost if worker crashes
   - Task result persisted in Redis

### Error Tracking

- All errors logged to database via ProcessingEvent
- Error messages returned to client
- Event audit trail for debugging

## Security Architecture

### Data Protection

- File validation (type, size)
- SQL injection prevention (ORM)
- CORS configuration (whitelisted origins)

### In Production

- HTTPS/WSS encryption
- JWT authentication
- Rate limiting
- Input sanitization
- Environment variable secrets

### Celery Task Security

- Task signing supported (via settings)
- Result backend can be secured

## Performance Optimization

### Caching

- Redis cache for job status
- Recent documents in memory
- Statistics cached with TTL

### Database Optimization

- Indexes on frequently queried columns
- Query optimization with SQLAlchemy
- Connection pooling

### WebSocket Optimization

- Connection pooling
- Message batching
- Idle timeout handling

## Deployment Architecture

### Docker Compose (Development)

```
┌──────────┐
│ Frontend │  (Node.js server)
├──────────┤
│ Backend  │  (Uvicorn)
├──────────┤
│ Database │  (PostgreSQL)
├──────────┤
│ Redis    │  (Message broker)
├──────────┤
│ Worker   │  (Celery)
└──────────┘
```

### Kubernetes (Production)

```
┌──────────────┐
│   Ingress    │
└──────────────┘
       ↓
┌──────────────┐
│  Frontend    │  (Multi-pod)
└──────────────┘
       ↓
┌──────────────┐
│   Backend    │  (Multi-pod, with service)
└──────────────┘
       ↓
┌──────────────┐
│  Database    │  (StatefulSet)
└──────────────┘
       ↓
┌──────────────┐
│   Redis      │  (StatefulSet for persistence)
└──────────────┘
       ↓
┌──────────────┐
│   Workers    │  (Multi-pod from Deployment)
└──────────────┘
```

## Monitoring & Observability

### Metrics to Track

1. **Application Metrics**:
   - API response times
   - Error rates by endpoint
   - Queue length
   - Worker utilization

2. **Infrastructure Metrics**:
   - CPU/Memory usage
   - Disk I/O
   - Network throughput
   - Database connections

3. **Business Metrics**:
   - Documents processed per hour
   - Average processing time
   - Success/failure rates
   - User retention

### Tools

- **Logs**: ELK Stack or Cloud Logging
- **Metrics**: Prometheus + Grafana
- **Tracing**: Jaeger or Zipkin
- **APM**: New Relic or DataDog

## Summary

The architecture successfully separates concerns while maintaining tight integration:

- **Frontend**: User interaction and visualization
- **API Layer**: Request routing and validation
- **Service Layer**: Business logic
- **Database**: Persistent state
- **Message Queue**: Asynchronous task management
- **Pub/Sub**: Event broadcasting
- **WebSocket**: Real-time updates

This design enables horizontal scaling, fault tolerance, and maintainability.
