"""SQLAlchemy models for database persistence."""
from sqlalchemy import Column, Integer, String, DateTime, JSON, Enum, Text, Float, LargeBinary
from sqlalchemy.sql import func
from app.database import Base
from enum import Enum as PyEnum
from datetime import datetime
import json


class JobStatus(PyEnum):
    """Job status enumeration."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Document(Base):
    """Document model."""
    
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(255), unique=True, index=True)
    
    # File metadata
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer)
    file_type = Column(String(50))
    
    # Processing status
    status = Column(String(50), default=JobStatus.QUEUED.value, index=True)
    progress = Column(Float, default=0.0)
    current_stage = Column(String(100))
    
    # Processing results
    parsed_content = Column(Text)
    extracted_data = Column(JSON)  # Structured extraction output
    reviewed_data = Column(JSON)  # User-edited extraction
    finalized = Column(Integer, default=0)  # Boolean as int
    
    # Error handling
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "job_id": self.job_id,
            "original_filename": self.original_filename,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "status": self.status,
            "progress": self.progress,
            "current_stage": self.current_stage,
            "parsed_content": self.parsed_content,
            "extracted_data": self.extracted_data,
            "reviewed_data": self.reviewed_data,
            "finalized": bool(self.finalized),
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class ProcessingEvent(Base):
    """Processing event log for audit trail."""
    
    __tablename__ = "processing_events"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(255), index=True)
    event_type = Column(String(100), index=True)
    stage = Column(String(100))
    status = Column(String(50))
    details = Column(JSON)
    timestamp = Column(DateTime, server_default=func.now(), index=True)
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "id": self.id,
            "job_id": self.job_id,
            "event_type": self.event_type,
            "stage": self.stage,
            "status": self.status,
            "details": self.details,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
