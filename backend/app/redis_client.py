"""Redis client for Pub/Sub and caching."""
import redis
import json
import logging
from app.config import settings
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client for Pub/Sub and caching."""
    
    def __init__(self, url: str):
        """Initialize Redis client."""
        self.redis = redis.from_url(url, decode_responses=True)
        self.pubsub_channel = "document_processing"
        logger.info("Redis client initialized")
    
    def publish_event(self, job_id: str, event_data: Dict[str, Any]) -> None:
        """Publish a progress event to Redis Pub/Sub."""
        try:
            message = {
                "job_id": job_id,
                **event_data
            }
            self.redis.publish(self.pubsub_channel, json.dumps(message))
            logger.debug(f"Published event for job {job_id}: {event_data.get('event_type')}")
        except Exception as e:
            logger.error(f"Error publishing event: {str(e)}")
    
    def set_job_status(self, job_id: str, status: str, ttl: int = 86400) -> None:
        """Set job status in cache."""
        try:
            self.redis.setex(f"job:{job_id}:status", ttl, status)
        except Exception as e:
            logger.error(f"Error setting job status: {str(e)}")
    
    def get_job_status(self, job_id: str) -> Optional[str]:
        """Get job status from cache."""
        try:
            return self.redis.get(f"job:{job_id}:status")
        except Exception as e:
            logger.error(f"Error getting job status: {str(e)}")
            return None
    
    def set_progress(self, job_id: str, progress: float, ttl: int = 86400) -> None:
        """Set job progress in cache."""
        try:
            self.redis.setex(f"job:{job_id}:progress", ttl, str(progress))
        except Exception as e:
            logger.error(f"Error setting progress: {str(e)}")
    
    def get_progress(self, job_id: str) -> Optional[float]:
        """Get job progress from cache."""
        try:
            progress = self.redis.get(f"job:{job_id}:progress")
            return float(progress) if progress else None
        except Exception as e:
            logger.error(f"Error getting progress: {str(e)}")
            return None
    
    def delete_job_cache(self, job_id: str) -> None:
        """Delete job cache entries."""
        try:
            self.redis.delete(f"job:{job_id}:status", f"job:{job_id}:progress")
        except Exception as e:
            logger.error(f"Error deleting job cache: {str(e)}")
    
    def close(self) -> None:
        """Close Redis connection."""
        try:
            self.redis.close()
        except Exception as e:
            logger.error(f"Error closing Redis connection: {str(e)}")


# Initialize global Redis client
redis_client = RedisClient(settings.redis_url)
