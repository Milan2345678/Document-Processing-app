"""Worker configuration for Celery."""
from app.workers import process_document, retry_document_processing

# This file is imported by Celery to discover tasks
__all__ = ["process_document", "retry_document_processing"]
