"""Celery tasks for background processing."""
import logging
import time
import json
import re
from collections import Counter
from datetime import datetime
from sqlalchemy.orm import Session
from app.celery_app import celery_app
from app.database import SessionLocal
from app.models import Document, ProcessingEvent, JobStatus
from app.redis_client import redis_client
import PyPDF2
from docx import Document as DocxDocument
from openpyxl import load_workbook
import os

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

logger = logging.getLogger(__name__)


def publish_progress_event(
    job_id: str,
    event_type: str,
    stage: str,
    progress: float,
    status: str = "processing",
    details: dict = None,
) -> None:
    """Publish progress event via Redis Pub/Sub."""
    event_data = {
        "job_id": job_id,
        "event_type": event_type,
        "stage": stage,
        "progress": progress,
        "status": status,
        "timestamp": datetime.utcnow().isoformat(),
        "details": details or {},
    }
    redis_client.publish_event(job_id, event_data)
    redis_client.set_job_status(job_id, status)
    redis_client.set_progress(job_id, progress)


def log_event(
    job_id: str,
    event_type: str,
    stage: str,
    status: str,
    details: dict = None,
) -> None:
    """Log processing event to database."""
    db = SessionLocal()
    try:
        event = ProcessingEvent(
            job_id=job_id,
            event_type=event_type,
            stage=stage,
            status=status,
            details=details or {},
        )
        db.add(event)
        db.commit()
    except Exception as e:
        logger.error(f"Error logging event: {str(e)}")
        db.rollback()
    finally:
        db.close()


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file."""
    try:
        text = ""
        with open(file_path, "rb") as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
        return text
    except Exception as e:
        logger.error(f"Error extracting PDF: {str(e)}")
        return ""


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from DOCX file."""
    try:
        doc = DocxDocument(file_path)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text
    except Exception as e:
        logger.error(f"Error extracting DOCX: {str(e)}")
        return ""


def extract_text_from_xlsx(file_path: str) -> str:
    """Extract text from XLSX file."""
    try:
        text = ""
        workbook = load_workbook(file_path)
        for sheet in workbook.sheetnames:
            ws = workbook[sheet]
            text += f"\n\n=== Sheet: {sheet} ===\n"
            for row in ws.iter_rows(values_only=True):
                text += " | ".join(str(cell) if cell else "" for cell in row) + "\n"
        return text
    except Exception as e:
        logger.error(f"Error extracting XLSX: {str(e)}")
        return ""


def extract_text_from_file(file_path: str, file_type: str) -> str:
    """Extract text from various file formats."""
    if file_type.lower().startswith("application/pdf") or file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_type.lower() == "application/vnd.openxmlformats-officedocument.wordprocessingml.document" or file_path.endswith(".docx"):
        return extract_text_from_docx(file_path)
    elif file_type.lower() == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" or file_path.endswith(".xlsx"):
        return extract_text_from_xlsx(file_path)
    elif file_path.endswith(".txt"):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading text file: {str(e)}")
            return ""
    else:
        # Default: try to read as text
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file as text: {str(e)}")
            return ""


def generate_extraction(text: str, filename: str, file_path: str = None, file_type: str = None) -> dict:
    """Generate structured extraction from text."""
    # Normalize and clean raw text
    cleaned_text = re.sub(r"[^\w\s]", " ", text)  # remove punctuation
    cleaned_text = re.sub(r"\s+", " ", cleaned_text).strip()

    lines = [l.strip() for l in text.split("\n") if l.strip()]

    # Title: first non-empty line or filename
    title = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
    if lines:
        title = lines[0][:100]

    # Summary: first 2-3 lines
    summary = " ".join(lines[:3])[:250] if lines else "No content extracted"

    # Tokenize and weigh keywords
    tokens = re.findall(r"\b[a-zA-Z]{4,}\b", cleaned_text.lower())
    stopwords = {
        "the", "a", "an", "and", "or", "in", "on", "at", "to", "for", "is", "are",
        "this", "that", "with", "as", "by", "from", "of", "it", "be", "has", "have",
        "was", "were", "will", "shall", "may", "can", "could", "would", "should", "document",
        "page", "pdf", "file", "data", "text", "number",
    }
    filtered_tokens = [t for t in tokens if t not in stopwords]
    word_count = len(filtered_tokens)
    keyword_counts = Counter(filtered_tokens)
    keywords = [kw for kw, _ in keyword_counts.most_common(10)]

    # Page count: use PDF method if available, else fallback word-count heuristic
    page_count = 1
    if file_path and file_path.lower().endswith(".pdf"):
        try:
            if fitz:
                with fitz.open(file_path) as pdf_doc:
                    page_count = pdf_doc.page_count
            else:
                with open(file_path, "rb") as f:
                    pdf_reader = PyPDF2.PdfReader(f)
                    page_count = len(pdf_reader.pages)
        except Exception as e:
            logger.warning(f"Could not determine PDF page count via library: {e}")
            # Fallback: estimate based on word count (250 words per page)
            page_count = max(1, word_count // 250)
    else:
        # For non-PDF: estimate based on word count (250 words ≈ 1 page)
        page_count = max(1, word_count // 250)

    return {
        "title": title,
        "category": "document",
        "summary": summary,
        "keywords": keywords,
        "word_count": word_count,
        "page_count": page_count,
        "extracted_date": datetime.utcnow().isoformat(),
        "status": "extracted",
    }


@celery_app.task(bind=True, name="process_document")
def process_document(self, job_id: str, document_id: int, file_path: str, file_type: str, filename: str):
    """Main task to process a document."""
    db = SessionLocal()
    
    try:
        # Get document from DB
        document = db.query(Document).filter(Document.job_id == job_id).first()
        if not document:
            logger.error(f"Document not found for job {job_id}")
            return {"status": "failed", "error": "Document not found"}
        
        # Update status to processing
        document.status = JobStatus.PROCESSING.value
        document.started_at = datetime.utcnow()
        db.commit()
        
        publish_progress_event(job_id, "job_started", "initial", 10.0, "processing")
        log_event(job_id, "job_started", "initial", "processing")
        
        # Stage 1: Parsing
        time.sleep(1)  # Simulate processing
        publish_progress_event(job_id, "document_parsing_started", "parsing", 20.0)
        log_event(job_id, "document_parsing_started", "parsing", "processing")
        
        time.sleep(1)
        # Extract text based on file type
        parsed_content = extract_text_from_file(file_path, file_type)
        
        document.parsed_content = parsed_content[:5000]  # Store first 5000 chars
        db.commit()
        
        publish_progress_event(job_id, "document_parsing_completed", "parsing", 40.0)
        log_event(job_id, "document_parsing_completed", "parsing", "processing")
        
        # Stage 2: Extraction
        time.sleep(1)
        publish_progress_event(job_id, "field_extraction_started", "extraction", 50.0)
        log_event(job_id, "field_extraction_started", "extraction", "processing")
        
        time.sleep(2)
        # Generate structured extraction
        extracted_data = generate_extraction(parsed_content, filename, file_path=file_path, file_type=file_type)
        
        document.extracted_data = extracted_data
        db.commit()
        
        publish_progress_event(job_id, "field_extraction_completed", "extraction", 80.0)
        log_event(job_id, "field_extraction_completed", "extraction", "processing")
        
        # Stage 3: Finalization
        time.sleep(1)
        publish_progress_event(job_id, "result_storage_started", "storage", 90.0)
        
        document.reviewed_data = extracted_data.copy()  # Initially same as extracted
        db.commit()
        
        publish_progress_event(job_id, "result_stored", "storage", 95.0)
        
        time.sleep(0.5)
        
        # Mark as completed
        document.status = JobStatus.COMPLETED.value
        document.progress = 100.0
        document.completed_at = datetime.utcnow()
        document.current_stage = "completed"
        db.commit()
        
        publish_progress_event(job_id, "job_completed", "final", 100.0, "completed")
        log_event(job_id, "job_completed", "final", "completed")
        
        redis_client.set_job_status(job_id, "completed")
        
        logger.info(f"Document {job_id} processed successfully")
        return {"status": "success", "job_id": job_id, "document_id": document_id}
        
    except Exception as e:
        logger.error(f"Error processing document {job_id}: {str(e)}", exc_info=True)
        
        if db.is_active:
            document = db.query(Document).filter(Document.job_id == job_id).first()
            if document:
                document.status = JobStatus.FAILED.value
                document.error_message = str(e)
                document.current_stage = "failed"
                db.commit()
        
        publish_progress_event(job_id, "job_failed", "error", 0.0, "failed", {"error": str(e)})
        log_event(job_id, "job_failed", "error", "failed", {"error": str(e)})
        redis_client.set_job_status(job_id, "failed")
        
        return {"status": "failed", "job_id": job_id, "error": str(e)}
        
    finally:
        db.close()


@celery_app.task(bind=True, name="retry_document_processing")
def retry_document_processing(self, job_id: str):
    """Retry processing a failed document."""
    db = SessionLocal()
    
    try:
        document = db.query(Document).filter(Document.job_id == job_id).first()
        if not document:
            logger.error(f"Document not found for retry: {job_id}")
            return {"status": "failed", "error": "Document not found"}
        
        if document.retry_count >= document.max_retries:
            logger.error(f"Max retries exceeded for {job_id}")
            return {"status": "failed", "error": "Max retries exceeded"}
        
        document.retry_count += 1
        document.status = JobStatus.QUEUED.value
        document.error_message = None
        db.commit()
        
        # Re-enqueue the task
        process_document.apply_async(
            args=(job_id, document.id, document.file_path, document.file_type, document.original_filename),
            countdown=5  # Wait 5 seconds before retrying
        )
        
        log_event(job_id, "retry_initiated", "retry", "queued", {"retry_count": document.retry_count})
        
        return {"status": "retrying", "job_id": job_id, "retry_count": document.retry_count}
        
    except Exception as e:
        logger.error(f"Error retrying document {job_id}: {str(e)}")
        return {"status": "failed", "error": str(e)}
    finally:
        db.close()
