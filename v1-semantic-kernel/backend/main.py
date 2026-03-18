"""FastAPI main application for student tutor (Semantic Kernel version)."""
import logging
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from routers import session_router, health_router

# Load environment
load_dotenv()

# Setup logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Student Tutor v1 (Semantic Kernel)",
    description="Phase 1: Student tutor built with Semantic Kernel (the OLD way)",
    version="0.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Register routers
app.include_router(health_router)
app.include_router(session_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Student Tutor v1 (Semantic Kernel)",
        "phase": "Phase 1 - Semantic Kernel (before migration)",
        "endpoints": {
            "health": "/health/",
            "session_start": "POST /session/start",
            "session_message": "POST /session/{session_id}/message",
            "session_transcript": "GET /session/{session_id}"
        }
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BACKEND_PORT", 8000))
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv("DEBUG", "false").lower() == "true"
    )
