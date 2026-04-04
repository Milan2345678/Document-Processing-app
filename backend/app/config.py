"""Application configuration."""
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql://user:password@localhost:5432/doc_processor"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/1"
    
    # API
    api_title: str = "Document Processing API"
    api_version: str = "1.0.0"
    debug: bool = True
    
    # JWT
    jwt_secret_key: str = "your-secret-key-change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration: int = 3600
    
    # Upload
    max_upload_size: int = 52428800  # 50MB
    allowed_extensions: str = "pdf,txt,docx,doc,xlsx,xls"
    upload_dir: str = "uploads"
    
    # CORS
    cors_origins_str: str = "http://localhost:3000,http://localhost:5173"
    cors_origins: List[str] = []
    
    @field_validator('cors_origins', mode='before')
    @classmethod
    def parse_cors_origins(cls, v, info):
        """Parse CORS origins from string if not directly provided."""
        if v and isinstance(v, list):
            return v
        if v and isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        cors_str = info.data.get('cors_origins_str', '')
        return [origin.strip() for origin in cors_str.split(",") if origin.strip()]
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
