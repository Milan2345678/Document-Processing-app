"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class DocumentUploadResponse(BaseModel):
    """Response structure for document upload endpoint."""
    uploaded: List[Dict[str, Any]]
    errors: List[Dict[str, str]]
    total: int
    successful: int

    class Config:
        from_attributes = True


class DocumentDetailSchema(BaseModel):
    """Full document details."""
    id: int
    job_id: str
    original_filename: str
    file_size: int
    file_type: str
    status: str
    progress: float
    current_stage: Optional[str]
    parsed_content: Optional[str]
    extracted_data: Optional[Dict[str, Any]]
    reviewed_data: Optional[Dict[str, Any]]
    finalized: bool
    error_message: Optional[str]
    retry_count: int
    created_at: datetime
    updated_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DocumentListSchema(BaseModel):
    """Document summary for list view."""
    id: int
    job_id: str
    original_filename: str
    file_type: str
    status: str
    progress: float
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    finalized: bool
    
    class Config:
        from_attributes = True


class DocumentReviewUpdate(BaseModel):
    """Schema for updating reviewed/finalized data."""
    reviewed_data: Dict[str, Any]
    finalized: bool = False


class ProgressEventSchema(BaseModel):
    """Schema for progress events."""
    job_id: str
    event_type: str  # e.g., 'job_queued', 'parsing_started', 'parsing_completed'
    stage: Optional[str] = None
    progress: float = 0.0
    status: str = "processing"
    message: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ExportSchema(BaseModel):
    """Schema for export response."""
    format: str  # 'json' or 'csv'
    filename: str
    data: Any


class ListDocumentsFilter(BaseModel):
    """Query parameters for listing documents."""
    status: Optional[str] = None
    search: Optional[str] = None
    sort_by: str = "created_at"
    sort_order: str = "desc"
    skip: int = 0
    limit: int = 50
