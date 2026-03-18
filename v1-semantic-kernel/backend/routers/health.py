"""Health check endpoint."""
from fastapi import APIRouter, HTTPException
from kernel import build_kernel

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/")
async def health_check():
    """Check API and kernel health."""
    try:
        # Verify kernel can be built
        kernel = build_kernel()
        return {
            "status": "ok",
            "kernel": "ready",
            "version": "0.1.0"
        }
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
