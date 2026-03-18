"""Session router for the student tutor (Semantic Kernel v1)."""
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from models.session import AgentResponse, SessionState, Message
from kernel.setup import build_kernel
from agents.orchestrator import build_orchestrator
from agents.classifier import ClassifierService
from semantic_kernel.agents import ChatCompletionAgent, ChatHistoryAgentThread

router = APIRouter(prefix="/session", tags=["session"])

# In-memory session storage
_sessions: dict[str, SessionState] = {}
# Per-session SK threads (preserve conversation history)
_threads: dict[str, ChatHistoryAgentThread] = {}
# Shared kernel + orchestrator (built once at startup via lifespan in main.py)
_kernel = None
_orchestrator: ChatCompletionAgent | None = None
_classifier = ClassifierService()


def init_agents():
    """Called from main.py lifespan to build kernel + orchestrator once."""
    global _kernel, _orchestrator
    _kernel = build_kernel()
    _orchestrator = build_orchestrator(_kernel)


class StartSessionRequest(BaseModel):
    student_name: Optional[str] = Field(None, description="Student's name (optional)")


class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, description="The student's message/question")


@router.post("/start")
async def start_session(request: StartSessionRequest) -> dict:
    """Start a new tutoring session and return a welcome message."""
    if _orchestrator is None:
        raise HTTPException(status_code=503, detail="Agents not initialised")

    session_id = str(uuid.uuid4())
    session = SessionState(session_id=session_id)
    _sessions[session_id] = session

    # Create a new SK thread for this session (holds ChatHistory)
    thread = ChatHistoryAgentThread()
    _threads[session_id] = thread

    welcome_prompt = (
        f"Briefly welcome {'student ' + request.student_name if request.student_name else 'the student'}. "
        "Tell them you can help with math, history, and English. Keep it to 2 sentences."
    )

    response_item = await _orchestrator.get_response(
        messages=welcome_prompt,
        thread=thread,
    )
    welcome_text = str(response_item.message.content)

    session.messages.append(Message(role="assistant", content=welcome_text))

    return {"session_id": session_id, "welcome": welcome_text}


@router.post("/{session_id}/message")
async def send_message(session_id: str, request: SendMessageRequest) -> AgentResponse:
    """Send a student message and get the tutor response."""
    if _orchestrator is None:
        raise HTTPException(status_code=503, detail="Agents not initialised")
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")

    session = _sessions[session_id]
    thread = _threads.get(session_id)
    if thread is None:
        raise HTTPException(status_code=404, detail="Session thread not found")

    # Persist student message
    session.messages.append(Message(role="user", content=request.message))

    # Step 1: Classify with separate Haiku classifier (SK pain point #1)
    classification = await _classifier.classify(request.message)
    category = classification.get("category", "UNKNOWN")

    # Step 2: Route via SK orchestrator (function calling to plugins)
    response_item = await _orchestrator.get_response(
        messages=request.message,
        thread=thread,
    )
    response_text = str(response_item.message.content)

    # Derive metadata for UI display
    plugin_invoked = {
        "MATH": "math.solve_math",
        "HISTORY": "history.answer_question",
        "ENGLISH": "english.help_writing",
        "ESCALATE": "escalation.alert_teacher",
    }.get(category)

    guardrail_triggered = any(
        phrase in response_text.lower()
        for phrase in ["alert", "escalat", "teacher has been", "inappropriate"]
    )

    # Persist assistant message
    session.messages.append(Message(role="assistant", content=response_text))
    session.updated_at = datetime.utcnow()
    session.current_plugin = plugin_invoked

    return AgentResponse(
        session_id=session_id,
        response=response_text,
        plugin_invoked=plugin_invoked,
        cache_hit=False,
        guardrail_triggered=guardrail_triggered,
        routing_method="sk-function-calling",
        classifier_category=category,
    )


@router.get("/{session_id}")
async def get_session(session_id: str) -> dict:
    """Return the full session transcript."""
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    session = _sessions[session_id]
    return {
        "session_id": session_id,
        "messages": [m.model_dump() for m in session.messages],
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat() if session.updated_at else None,
    }
