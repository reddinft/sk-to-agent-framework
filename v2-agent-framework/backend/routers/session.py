"""
Session management API routes.
POST /session/start — start new session
POST /session/message — send message to session
GET /session/{id} — get session transcript
"""
import logging
import uuid
from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from models.session import (
    SessionRequest,
    SessionResponse,
    SessionTranscriptResponse,
    MessageModel,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/session", tags=["session"])

# In-memory session store: {session_id: session_data}
SESSIONS: Dict[str, Dict[str, Any]] = {}


@router.post("/start", response_model=SessionResponse)
async def start_session(request: SessionRequest, workflow=None):
    """
    Start a new tutoring session.
    Returns session_id and initial response from triage agent.
    """
    if workflow is None:
        raise HTTPException(status_code=500, detail="Workflow not initialized")
    
    session_id = str(uuid.uuid4())
    
    try:
        # Run workflow with initial message
        events = []
        current_agent = "triage_agent"
        response_text = ""
        
        async for event in workflow.run(request.initial_message, stream=True):
            events.append(event)
            if hasattr(event, "data") and hasattr(event.data, "text"):
                response_text += event.data.text or ""
            if hasattr(event, "type") and event.type == "handoff_sent":
                current_agent = event.data.target
        
        # Store session
        SESSIONS[session_id] = {
            "student_name": request.student_name,
            "created_at": MessageModel.__fields__["timestamp"].default_factory(),
            "messages": [
                MessageModel(role="student", text=request.initial_message),
                MessageModel(
                    role="agent",
                    agent_name=current_agent,
                    text=response_text,
                ),
            ],
            "current_agent": current_agent,
            "workflow": workflow,
        }
        
        logger.info(f"Started session {session_id} for {request.student_name}")
        
        return SessionResponse(
            session_id=session_id,
            agent_response=response_text,
            current_agent=current_agent,
            cache_hit=False,
        )
    
    except Exception as e:
        logger.error(f"Failed to start session: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.post("/message", response_model=SessionResponse)
async def send_message(session_id: str, message: str):
    """
    Send a message to an active session.
    Returns agent response and current agent.
    """
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = SESSIONS[session_id]
    workflow = session["workflow"]
    
    try:
        # Run workflow with new message
        events = []
        current_agent = session["current_agent"]
        response_text = ""
        cache_hit = False
        
        async for event in workflow.run(message, stream=True):
            events.append(event)
            if hasattr(event, "data") and hasattr(event.data, "text"):
                response_text += event.data.text or ""
            if hasattr(event, "type") and "cache" in event.type.lower():
                cache_hit = True
            if hasattr(event, "type") and event.type == "handoff_sent":
                current_agent = event.data.target
        
        # Update session
        session["messages"].append(
            MessageModel(role="student", text=message)
        )
        session["messages"].append(
            MessageModel(
                role="agent",
                agent_name=current_agent,
                text=response_text,
            )
        )
        session["current_agent"] = current_agent
        
        logger.info(f"Session {session_id}: agent={current_agent}, cache_hit={cache_hit}")
        
        return SessionResponse(
            session_id=session_id,
            agent_response=response_text,
            current_agent=current_agent,
            cache_hit=cache_hit,
        )
    
    except Exception as e:
        logger.error(f"Failed to send message: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")


@router.get("/{session_id}", response_model=SessionTranscriptResponse)
async def get_session(session_id: str):
    """Get full transcript of a session."""
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = SESSIONS[session_id]
    return SessionTranscriptResponse(
        session_id=session_id,
        student_name=session["student_name"],
        created_at=session["created_at"],
        messages=session["messages"],
        status="active",
    )
