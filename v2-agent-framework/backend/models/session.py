"""
Pydantic models for session management.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class MessageModel(BaseModel):
    """A single message in a session."""
    role: str  # "student" or "agent"
    agent_name: Optional[str] = None  # which agent sent it
    text: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SessionRequest(BaseModel):
    """Start a new session."""
    student_name: str = "Student"
    initial_message: str


class SessionResponse(BaseModel):
    """Response from /session/start or /session/message."""
    session_id: str
    agent_response: str
    current_agent: str
    handoff_info: Optional[str] = None  # e.g., "Handoff: triage → math_agent"
    cache_hit: bool = False


class SessionTranscriptResponse(BaseModel):
    """Full transcript of a session."""
    session_id: str
    student_name: str
    created_at: datetime
    messages: List[MessageModel]
    status: str = "active"  # or "terminated"


class HealthResponse(BaseModel):
    """Health check response."""
    ok: bool
    cache_enabled: bool
    agents: List[str]
    qdrant_healthy: bool = False
