"""Tests for services."""
from app.services import DocumentService
from app.models import Document, JobStatus


def test_get_statistics(db):
    """Test getting statistics."""
    # Add test documents
    for status in [JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.QUEUED.value]:
        doc = Document(
            job_id=f"test_{status}",
            original_filename="test.pdf",
            file_path="/tmp/test.pdf",
            file_size=1024,
            file_type="application/pdf",
            status=status,
        )
        db.add(doc)
    db.commit()
    
    stats = DocumentService.get_statistics(db)
    assert stats["total"] == 3
    assert stats["completed"] == 1
    assert stats["failed"] == 1


def test_list_documents_filtering(db, sample_document):
    """Test document listing with filters."""
    docs, total = DocumentService.list_documents(db, status="queued")
    assert total == 1
    assert len(docs) == 1


def test_list_documents_search(db):
    """Test document listing with search."""
    doc = Document(
        job_id="test_search",
        original_filename="test_document.pdf",
        file_path="/tmp/test.pdf",
        file_size=1024,
        file_type="application/pdf",
        status=JobStatus.QUEUED.value,
    )
    db.add(doc)
    db.commit()
    
    docs, total = DocumentService.list_documents(db, search="test_document")
    assert len(docs) == 1
    assert docs[0].original_filename == "test_document.pdf"


def test_update_reviewed_data(db, sample_document):
    """Test updating reviewed data."""
    new_data = {"title": "Updated Title", "status": "reviewed"}
    
    updated = DocumentService.update_reviewed_data(
        db, sample_document.id, new_data, finalized=True
    )
    
    assert updated.reviewed_data == new_data
    assert updated.finalized == 1
