"""Pytest fixtures and configuration."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
import os
import tempfile
from app.main import app
from app.database import Base, get_db
from app.models import Document

# Use SQLite for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


Base.metadata.create_all(bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture
def db():
    """Create test database session."""
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    yield db
    db.close()
    
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_client():
    """Create test client."""
    return client


@pytest.fixture
def sample_document(db):
    """Create sample document for testing."""
    doc = Document(
        job_id="test_job_123",
        original_filename="test.pdf",
        file_path="/tmp/test.pdf",
        file_size=1024,
        file_type="application/pdf",
        status="queued",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc
