"""FastAPI main application for student tutor (Semantic Kernel v1)."""
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Build kernel + agents once at startup."""
    from routers.session import init_agents
    logger.info("Building Semantic Kernel and orchestrator...")
    init_agents()
    logger.info("Agents ready.")
    yield


app = FastAPI(
    title="Student Tutor v1 (Semantic Kernel)",
    description="Phase 1: Student tutor built the old way with Semantic Kernel — the 'before' migration snapshot.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from routers.session import router as session_router
from routers.health import router as health_router

app.include_router(health_router)
app.include_router(session_router)


@app.get("/")
async def root():
    return {
        "name": "Student Tutor v1 (Semantic Kernel)",
        "phase": "Phase 1 — Semantic Kernel (before migration)",
        "sk_version": "1.41.0",
        "endpoints": {
            "health": "GET /health/",
            "session_start": "POST /session/start",
            "session_message": "POST /session/{session_id}/message",
            "session_transcript": "GET /session/{session_id}",
        },
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("BACKEND_PORT", 8000)),
        reload=False,
    )
