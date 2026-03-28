"""Business logic services."""
import os
import uuid
import logging
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models import Document, JobStatus, ProcessingEvent
from app.workers import process_document, retry_document_processing
from app.celery_app import celery_app
from app.redis_client import redis_client
import json
import csv
from io import StringIO

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for document operations."""
    
    @staticmethod
    def create_upload(
        db: Session,
        file_path: str,
        filename: str,
        file_size: int,
        file_type: str,
    ) -> Document:
        """Create a document record and enqueue for processing."""
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        
        document = Document(
            job_id=job_id,
            original_filename=filename,
            file_path=file_path,
            file_size=file_size,
            file_type=file_type,
            status=JobStatus.QUEUED.value,
            progress=0.0,
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        logger.info(f"Created document {job_id} for file {filename}")
        
        # Enqueue processing task
        process_document.apply_async(
            args=(job_id, document.id, file_path, file_type, filename),
            countdown=1  # Start after 1 second
        )
        
        redis_client.publish_event(job_id, {
            "event_type": "job_queued",
            "stage": "initial",
            "progress": 0.0,
            "status": "queued",
        })
        
        return document
    
    @staticmethod
    def get_document(db: Session, document_id: int) -> Optional[Document]:
        """Get document by ID."""
        return db.query(Document).filter(Document.id == document_id).first()
    
    @staticmethod
    def get_document_by_job_id(db: Session, job_id: str) -> Optional[Document]:
        """Get document by job ID."""
        return db.query(Document).filter(Document.job_id == job_id).first()
    
    @staticmethod
    def list_documents(
        db: Session,
        status: Optional[str] = None,
        search: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[List[Document], int]:
        """List documents with filtering and sorting."""
        query = db.query(Document)
        
        if status:
            query = query.filter(Document.status == status)
        
        if search:
            query = query.filter(
                Document.original_filename.ilike(f"%{search}%")
                | Document.job_id.ilike(f"%{search}%")
            )
        
        # Get total count before pagination
        total = query.count()
        
        # Sort
        if sort_by == "created_at":
            sort_col = Document.created_at
        elif sort_by == "updated_at":
            sort_col = Document.updated_at
        elif sort_by == "file_size":
            sort_col = Document.file_size
        else:
            sort_col = Document.created_at
        
        if sort_order.lower() == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())
        
        documents = query.offset(skip).limit(limit).all()
        
        return documents, total
    
    @staticmethod
    def update_reviewed_data(
        db: Session,
        document_id: int,
        reviewed_data: Dict[str, Any],
        finalized: bool = False,
    ) -> Optional[Document]:
        """Update reviewed data and optionally finalize."""
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            return None
        
        document.reviewed_data = reviewed_data
        if finalized:
            document.finalized = 1
        
        db.commit()
        db.refresh(document)
        
        logger.info(f"Updated document {document.job_id} - finalized: {finalized}")
        
        return document
    
    @staticmethod
    def retry_document(db: Session, document_id: int) -> Optional[Document]:
        """Retry a failed document."""
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            return None
        
        if document.status != JobStatus.FAILED.value:
            logger.warning(f"Document {document.id} is not in FAILED state, cannot retry")
            return document
        
        if document.retry_count >= document.max_retries:
            logger.warning(f"Document {document.id} has exceeded max retries")
            return document
        
        # Enqueue retry task
        retry_document_processing.apply_async(args=(document.job_id,))
        
        return document
    
    @staticmethod
    def get_events(db: Session, job_id: str) -> List[ProcessingEvent]:
        """Get all events for a job."""
        return db.query(ProcessingEvent).filter(
            ProcessingEvent.job_id == job_id
        ).order_by(ProcessingEvent.timestamp.asc()).all()
    
    @staticmethod
    def export_document(
        document: Document,
        format: str = "json",
    ) -> bytes:
        """Export document in specified format."""
        export_data = {
            "job_id": document.job_id,
            "filename": document.original_filename,
            "extracted_data": document.extracted_data or {},
            "reviewed_data": document.reviewed_data or document.extracted_data or {},
            "finalized": bool(document.finalized),
            "processed_at": document.completed_at.isoformat() if document.completed_at else None,
        }
        
        if format.lower() == "json":
            return json.dumps(export_data, indent=2).encode()
        elif format.lower() == "csv":
            # Convert to CSV format
            output = StringIO()
            
            # Flatten the data for CSV
            flat_data = {
                "Job ID": document.job_id,
                "Filename": document.original_filename,
                "Finalized": str(document.finalized),
                "Processed At": document.completed_at.isoformat() if document.completed_at else "",
            }
            
            # Add extracted fields
            if export_data["extracted_data"]:
                for key, value in export_data["extracted_data"].items():
                    flat_data[f"Extracted_{key}"] = str(value)
            
            # Add reviewed fields
            if export_data["reviewed_data"]:
                for key, value in export_data["reviewed_data"].items():
                    flat_data[f"Reviewed_{key}"] = str(value)
            
            writer = csv.DictWriter(output, fieldnames=flat_data.keys())
            writer.writeheader()
            writer.writerow(flat_data)
            
            return output.getvalue().encode()
        else:
            # Default to JSON
            return json.dumps(export_data, indent=2).encode()
    
    @staticmethod
    def cancel_document(db: Session, document_id: int) -> Optional[Document]:
        """Cancel document processing."""
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            return None
        
        if document.status in [JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.CANCELLED.value]:
            logger.warning(f"Cannot cancel document {document.id} in {document.status} state")
            return document
        
        # Try to revoke Celery task
        try:
            # Kill any pending tasks for this job
            celery_app.control.revoke(document.job_id, terminate=True)
        except Exception as e:
            logger.warning(f"Could not revoke task for {document.job_id}: {str(e)}")
        
        document.status = JobStatus.CANCELLED.value
        db.commit()
        db.refresh(document)
        
        logger.info(f"Cancelled document {document.job_id}")
        
        return document
    
    @staticmethod
    def get_statistics(db: Session) -> Dict[str, Any]:
        """Get processing statistics."""
        total = db.query(Document).count()
        
        stats = {
            "total": total,
            "queued": db.query(Document).filter(Document.status == JobStatus.QUEUED.value).count(),
            "processing": db.query(Document).filter(Document.status == JobStatus.PROCESSING.value).count(),
            "completed": db.query(Document).filter(Document.status == JobStatus.COMPLETED.value).count(),
            "failed": db.query(Document).filter(Document.status == JobStatus.FAILED.value).count(),
            "finalized": db.query(Document).filter(Document.finalized == 1).count(),
        }
        
        return stats
