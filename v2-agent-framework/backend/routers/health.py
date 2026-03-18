"""
Health check routes.
"""
import logging
from fastapi import APIRouter, Depends
from qdrant_client.async_client import AsyncQdrantClient
import os

from models.session import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


async def check_qdrant_health() -> bool:
    """Check if Qdrant is healthy."""
    try:
        qdrant_url = os.getenv("QDRANT_URL", "http://localhost:6333")
        client = AsyncQdrantClient(url=qdrant_url)
        await client.get_collections()
        return True
    except Exception as e:
        logger.warning(f"Qdrant health check failed: {e}")
        return False


@router.get("", response_model=HealthResponse)
async def health_check(qdrant_healthy: bool = Depends(check_qdrant_health)):
    """Health check endpoint."""
    cache_enabled = os.getenv("SEMANTIC_CACHE_ENABLED", "true").lower() == "true"
    
    return HealthResponse(
        ok=True,
        cache_enabled=cache_enabled,
        agents=["triage", "math", "history", "english", "escalation"],
        qdrant_healthy=qdrant_healthy,
    )
