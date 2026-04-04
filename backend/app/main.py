"""FastAPI application entry point."""
import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from datetime import datetime
import aioredis
import json
import asyncio
import csv
from io import StringIO

from app.config import settings
from app.database import get_db, init_db
from app.models import Document, JobStatus
from app.schemas import (
    DocumentUploadResponse,
    DocumentDetailSchema,
    DocumentListSchema,
    DocumentReviewUpdate,
    ListDocumentsFilter,
)
from app.services import DocumentService
from app.redis_client import redis_client

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create uploads directory if it doesn't exist
os.makedirs(settings.upload_dir, exist_ok=True)


# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events."""
    # Startup
    logger.info("Starting up application")
    init_db()
    yield
    # Shutdown
    logger.info("Shutting down application")
    redis_client.close()


# Create FastAPI app
app = FastAPI(
    title=settings.api_title,
    version=settings.api_version,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================
# WebSocket Connections Manager
# =====================

class ConnectionManager:
    """Manage WebSocket connections for progress tracking."""
    
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, job_id: str, websocket: WebSocket):
        """Accept WebSocket connection."""
        await websocket.accept()
        if job_id not in self.active_connections:
            self.active_connections[job_id] = []
        self.active_connections[job_id].append(websocket)
    
    def disconnect(self, job_id: str, websocket: WebSocket):
        """Disconnect WebSocket."""
        if job_id in self.active_connections:
            self.active_connections[job_id].remove(websocket)
            if not self.active_connections[job_id]:
                del self.active_connections[job_id]
    
    async def broadcast(self, job_id: str, message: dict):
        """Broadcast message to all WebSocket connections for a job."""
        if job_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[job_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending to WebSocket: {str(e)}")
                    disconnected.append(connection)
            
            # Remove disconnected connections
            for conn in disconnected:
                self.disconnect(job_id, conn)


manager = ConnectionManager()


# Redis Pub/Sub listener task
async def listen_redis_pubsub():
    """Listen to Redis Pub/Sub for progress events."""
    redis = await aioredis.from_url(settings.redis_url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe("document_processing")
    
    logger.info("Started listening to Redis Pub/Sub")
    
    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    job_id = data.get("job_id")
                    
                    # Broadcast to connected WebSocket clients
                    await manager.broadcast(job_id, data)
                except Exception as e:
                    logger.error(f"Error processing Pub/Sub message: {str(e)}")
    except asyncio.CancelledError:
        logger.info("Pub/Sub listener cancelled")
    finally:
        await pubsub.unsubscribe("document_processing")
        await redis.close()


# =====================
# Health & Status
# =====================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check Redis connection
        redis_status = redis_client.get_job_status("health_check")
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "redis": "connected"
        }
    except Exception as e:
        logger.warning(f"Health check - Redis unavailable: {str(e)}")
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "redis": "unavailable"
        }


@app.get("/statistics")
async def get_statistics(db: Session = Depends(get_db)):
    """Get processing statistics."""
    stats = DocumentService.get_statistics(db)
    return stats


# =====================
# Document Upload
# =====================

@app.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """Upload one or more documents for processing."""
    uploaded = []
    errors = []

    try:
        for file in files:
            try:
                # Validate file
                if not file.filename:
                    errors.append({"file": "unknown", "error": "No filename provided"})
                    continue

                # Check file extension
                allowed = [v.strip().lower() for v in settings.allowed_extensions.split(",") if v.strip()]
                file_ext = file.filename.rsplit(".", 1)[-1].lower()
                if file_ext not in allowed:
                    errors.append({
                        "file": file.filename,
                        "error": f"File type {file_ext} not allowed"
                    })
                    continue

                # Save file
                file_path = os.path.join(settings.upload_dir, f"{uuid.uuid4()}_{file.filename}")

                content = await file.read()

                # Check file size
                if len(content) > settings.max_upload_size:
                    errors.append({
                        "file": file.filename,
                        "error": "File too large"
                    })
                    continue

                with open(file_path, "wb") as f:
                    f.write(content)

                # Create document record and enqueue processing
                doc = DocumentService.create_upload(
                    db=db,
                    file_path=file_path,
                    filename=file.filename,
                    file_size=len(content),
                    file_type=file.content_type or "application/octet-stream",
                )

                uploaded.append({
                    "id": doc.id,
                    "job_id": doc.job_id,
                    "original_filename": doc.original_filename,
                    "status": doc.status,
                    "created_at": doc.created_at.isoformat(),
                })

            except Exception as e:
                logger.error(f"Error uploading file {file.filename if file else 'unknown'}: {str(e)}", exc_info=True)
                errors.append({
                    "file": file.filename if file else "unknown",
                    "error": "Internal server error while uploading",
                })

    except Exception as top_error:
        logger.exception("Unexpected upload error")
        raise HTTPException(status_code=500, detail="Unexpected server error during file upload")

    return {
        "uploaded": uploaded,
        "errors": errors,
        "total": len(files),
        "successful": len(uploaded),
    }


# =====================
# Document Management
# =====================

@app.get("/documents", response_model=dict)
async def list_documents(
    status: str = Query(None),
    search: str = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    skip: int = Query(0),
    limit: int = Query(50),
    db: Session = Depends(get_db),
):
    """List documents with filtering and pagination."""
    documents, total = DocumentService.list_documents(
        db=db,
        status=status,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        skip=skip,
        limit=limit,
    )
    
    return {
        "documents": [DocumentListSchema.model_validate(doc) for doc in documents],
        "total": total,
        "skip": skip,
        "limit": limit,
    }


@app.get("/documents/{document_id}", response_model=DocumentDetailSchema)
async def get_document(document_id: int, db: Session = Depends(get_db)):
    """Get document details."""
    document = DocumentService.get_document(db, document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document


@app.post("/documents/{document_id}/review", response_model=DocumentDetailSchema)
async def update_document_review(
    document_id: int,
    update: DocumentReviewUpdate,
    db: Session = Depends(get_db),
):
    """Update reviewed data for a document."""
    document = DocumentService.update_reviewed_data(
        db=db,
        document_id=document_id,
        reviewed_data=update.reviewed_data,
        finalized=update.finalized,
    )
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return document


@app.post("/documents/{document_id}/retry")
async def retry_document(document_id: int, db: Session = Depends(get_db)):
    """Retry a failed document."""
    document = DocumentService.retry_document(db, document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "job_id": document.job_id,
        "status": document.status,
        "retry_count": document.retry_count,
        "message": "Document enqueued for retry"
    }


@app.post("/documents/{document_id}/cancel")
async def cancel_document(document_id: int, db: Session = Depends(get_db)):
    """Cancel document processing."""
    document = DocumentService.cancel_document(db, document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {
        "job_id": document.job_id,
        "status": document.status,
        "message": "Document processing cancelled"
    }


# =====================
# Progress & Events
# =====================

@app.websocket("/ws/progress/{job_id}")
async def websocket_progress(job_id: str, websocket: WebSocket, db: Session = Depends(get_db)):
    """WebSocket endpoint for real-time progress tracking."""
    # Verify job exists
    document = DocumentService.get_document_by_job_id(db, job_id)
    if not document:
        await websocket.close(code=4004, reason="Job not found")
        return
    
    await manager.connect(job_id, websocket)
    
    try:
        # Send current status immediately
        current_status = redis_client.get_job_status(job_id)
        current_progress = redis_client.get_progress(job_id)
        
        await websocket.send_json({
            "job_id": job_id,
            "status": current_status or document.status,
            "progress": float(current_progress) if current_progress else document.progress,
            "stage": document.current_stage,
        })
        
        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            # Server doesn't need to process incoming messages for this simple implementation
    
    except WebSocketDisconnect:
        manager.disconnect(job_id, websocket)


@app.get("/documents/{document_id}/events")
async def get_document_events(
    document_id: int,
    db: Session = Depends(get_db),
):
    """Get processing events for a document."""
    document = DocumentService.get_document(db, document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    events = DocumentService.get_events(db, document.job_id)
    
    return {
        "job_id": document.job_id,
        "events": [event.to_dict() for event in events],
    }


# =====================
# Export
# =====================

@app.get("/documents/{document_id}/export/{format}")
async def export_document(
    document_id: int,
    format: str = "json",
    db: Session = Depends(get_db),
):
    """Export document in specified format."""
    document = DocumentService.get_document(db, document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.status != JobStatus.COMPLETED.value:
        raise HTTPException(
            status_code=400,
            detail="Document processing must be completed before export"
        )
    
    if format not in ["json", "csv"]:
        raise HTTPException(status_code=400, detail="Format must be 'json' or 'csv'")
    
    data = DocumentService.export_document(document, format)
    
    filename = f"{document.job_id}.{format}"
    
    return StreamingResponse(
        iter([data]),
        media_type="application/json" if format == "json" else "text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# =====================
# Batch Export
# =====================

@app.post("/documents/batch-export")
async def batch_export(
    format: str = Query("json"),
    status: str = Query(None),
    db: Session = Depends(get_db),
):
    """Export multiple documents."""
    documents, _ = DocumentService.list_documents(
        db=db,
        status=status or JobStatus.COMPLETED.value,
        limit=10000,
    )
    
    if format.lower() == "json":
        exports = []
        for doc in documents:
            data = api_dict_parse(doc)
            exports.append(data)
        
        result = json.dumps(exports, indent=2).encode()
        media_type = "application/json"
    elif format.lower() == "csv":
        # Create CSV with all documents
        output = StringIO()
        writer = None
        
        for doc in documents:
            flat_data = {
                "Job ID": doc.job_id,
                "Filename": doc.original_filename,
                "Status": doc.status,
                "Finalized": str(doc.finalized),
            }
            
            if doc.reviewed_data:
                for key, value in doc.reviewed_data.items():
                    flat_data[f"Reviewed_{key}"] = str(value)
            
            if writer is None:
                writer = csv.DictWriter(output, fieldnames=flat_data.keys())
                writer.writeheader()
            
            writer.writerow(flat_data)
        
        result = output.getvalue().encode()
        media_type = "text/csv"
    else:
        raise HTTPException(status_code=400, detail="Format must be 'json' or 'csv'")
    
    filename = f"documents_export.{format}"
    
    return StreamingResponse(
        iter([result]),
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


def api_dict_parse(document):
    """Convert document to export dict."""
    return {
        "job_id": document.job_id,
        "filename": document.original_filename,
        "status": document.status,
        "finalized": bool(document.finalized),
        "extracted_data": document.extracted_data or {},
        "reviewed_data": document.reviewed_data or {},
        "processed_at": document.completed_at.isoformat() if document.completed_at else None,
    }


# Serve the compiled React frontend if it is available
static_dir = Path(__file__).resolve().parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


# Startup event to initialize Redis Pub/Sub listener
@app.on_event("startup")
async def startup_event():
    """Initialize background tasks on startup."""
    asyncio.create_task(listen_redis_pubsub())
    logger.info("Application started")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
