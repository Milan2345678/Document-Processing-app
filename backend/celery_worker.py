"""Worker configuration for Celery."""
from app.celery_app import celery_app
from app.workers import process_document, retry_document_processing

# This file is imported by Celery to discover tasks
__all__ = ["celery_app", "process_document", "retry_document_processing"]
