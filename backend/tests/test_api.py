"""Tests for API endpoints."""
import pytest
from app.models import Document, JobStatus


def test_health_check(test_client):
    """Test health check endpoint."""
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_statistics(test_client, db):
    """Test statistics endpoint."""
    # Add test document
    doc = Document(
        job_id="test_job",
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_size=1024,
        file_type="application/pdf",
        status=JobStatus.COMPLETED.value,
    )
    db.add(doc)
    db.commit()
    
    response = test_client.get("/statistics")
    assert response.status_code == 200
    
    stats = response.json()
    assert stats["total"] == 1
    assert stats["completed"] == 1


def test_upload_document(test_client, tmp_path):
    """Test document upload."""
    # Create test file
    test_file = tmp_path / "test.txt"
    test_file.write_text("Test content")
    
    with open(test_file, "rb") as f:
        files = [("files", ("test.txt", f, "text/plain"))]
        response = test_client.post("/documents/upload", files=files)
    
    assert response.status_code == 200
    data = response.json()
    assert data["successful"] == 1


def test_list_documents(test_client, sample_document):
    """Test listing documents."""
    response = test_client.get("/documents")
    assert response.status_code == 200
    
    data = response.json()
    assert data["total"] == 1
    assert len(data["documents"]) == 1


def test_get_document(test_client, sample_document):
    """Test getting single document."""
    response = test_client.get(f"/documents/{sample_document.id}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["job_id"] == "test_job_123"
    assert data["original_filename"] == "test.pdf"


def test_document_not_found(test_client):
    """Test getting non-existent document."""
    response = test_client.get("/documents/9999")
    assert response.status_code == 404


def test_list_documents_with_filter(test_client, sample_document):
    """Test listing documents with filters."""
    response = test_client.get("/documents?status=queued")
    assert response.status_code == 200
    
    data = response.json()
    assert data["total"] == 1


def test_update_document_review(test_client, sample_document):
    """Test updating document review."""
    review_data = {
        "reviewed_data": {
            "title": "Reviewed Title",
            "status": "reviewed",
        },
        "finalized": True,
    }
    
    response = test_client.post(
        f"/documents/{sample_document.id}/review",
        json=review_data
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["finalized"] is True
