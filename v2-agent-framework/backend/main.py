"""
FastAPI backend for Student Tutor Agent Framework PoC.
Entrypoint: uvicorn main:app
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from agents.triage import create_triage_agent
from agents.math_agent import create_math_agent
from agents.history_agent import create_history_agent
from agents.english_agent import create_english_agent
from agents.escalation_agent import create_escalation_agent
from agents.clients import create_openai_client

from middleware.guardrail import ModerationGuardrailMiddleware
from middleware.semantic_cache import SemanticCacheMiddleware

from workflows.tutor_workflow import build_tutor_workflow

from routers import session, health

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialize agents and workflow on startup.
    """
    logger.info("Starting up Student Tutor Agent Framework PoC...")
    
    try:
        # Create clients — all OpenAI (Anthropic SDK incompatible with MAF RC4)
        openai_client = create_openai_client()

        # Create middleware
        guardrail = ModerationGuardrailMiddleware()
        cache_enabled = os.getenv("SEMANTIC_CACHE_ENABLED", "true").lower() == "true"
        semantic_cache = SemanticCacheMiddleware(enabled=cache_enabled)

        # Create agents — middleware passed at construction (MAF pattern)
        triage = create_triage_agent(openai_client, middleware=[guardrail])
        math_agent = create_math_agent(openai_client, middleware=[guardrail, semantic_cache])
        history_agent = create_history_agent(openai_client, middleware=[guardrail, semantic_cache])
        english_agent = create_english_agent(openai_client, middleware=[guardrail, semantic_cache])
        escalation_agent = create_escalation_agent(openai_client, middleware=[guardrail])
        
        # Build workflow
        workflow = build_tutor_workflow(
            triage,
            math_agent,
            history_agent,
            english_agent,
            escalation_agent,
        )
        
        app.state.workflow = workflow
        app.state.semantic_cache = semantic_cache
        
        logger.info("✅ Agents and workflow initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize: {e}")
        raise
    
    yield
    
    logger.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Student Tutor Agent Framework PoC",
    description="Tutoring workflow using Microsoft Agent Framework",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)


@app.post("/session/start")
async def start_session(request: dict):
    """Start a new tutoring session."""
    from models.session import SessionRequest
    req = SessionRequest(**request)
    return await session.start_session(req, app.state.workflow)


@app.post("/session/message")
async def send_message(request: dict):
    """Send a message to an active session."""
    session_id = request.get("session_id")
    message = request.get("message")
    if not session_id or not message:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="session_id and message required")
    return await session.send_message(session_id, message)


@app.get("/session/{session_id}")
async def get_session(session_id: str):
    """Get session transcript."""
    return await session.get_session(session_id)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Student Tutor Agent Framework PoC",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("SERVER_HOST", "0.0.0.0")
    port = int(os.getenv("SERVER_PORT", "8000"))
    
    uvicorn.run(app, host=host, port=port)
