"""Session router for the student tutor."""
import uuid
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from models.session import AgentResponse, SessionState, Message
from kernel import build_kernel
from agents.orchestrator import build_orchestrator
from agents.classifier import ClassifierService
from semantic_kernel.memory import SemanticTextMemory, VolatileMemoryStore

router = APIRouter(prefix="/session", tags=["session"])

# In-memory session storage
_sessions: dict[str, SessionState] = {}
_classifier = ClassifierService()


class StartSessionRequest(BaseModel):
    """Request to start a new session."""
    student_name: Optional[str] = Field(None, description="Student's name (optional)")


class SendMessageRequest(BaseModel):
    """Request to send a message in a session."""
    message: str = Field(..., description="The student's message/question")


@router.post("/start")
async def start_session(request: StartSessionRequest) -> dict:
    """
    Start a new tutoring session.
    
    Returns:
        - session_id: Unique session identifier
        - welcome: Welcome message from orchestrator
    """
    try:
        # Create session
        session_id = str(uuid.uuid4())
        session = SessionState(session_id=session_id)
        _sessions[session_id] = session
        
        # Build kernel and orchestrator
        kernel = build_kernel()
        orchestrator = build_orchestrator(kernel)
        
        # Generate welcome message
        welcome_prompt = (
            f"Welcome message for a student{f' named {request.student_name}' if request.student_name else ''}. "
            "Be friendly and encouraging. Tell them you're here to help with math, history, and English."
        )
        
        # Invoke orchestrator for welcome (without tools)
        welcome_response = await orchestrator.invoke(
            input=welcome_prompt,
            kernel_arguments={}
        )
        
        welcome_text = str(welcome_response.chat_history[-1].content) if welcome_response.chat_history else "Welcome!"
        
        # Store welcome in session
        session.messages.append(Message(role="assistant", content=welcome_text))
        
        return {
            "session_id": session_id,
            "welcome": welcome_text
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.post("/{session_id}/message")
async def send_message(session_id: str, request: SendMessageRequest) -> AgentResponse:
    """
    Send a message to the tutor.
    
    Args:
        session_id: The session ID
        request: Message content
        
    Returns:
        AgentResponse with tutor's response and metadata
    """
    # Validate session
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = _sessions[session_id]
    
    try:
        # Store student message
        session.messages.append(Message(role="user", content=request.message))
        
        # Step 1: Classify the question
        classification = await _classifier.classify(request.message)
        category = classification.get("category")
        
        # Step 2: Build kernel and orchestrator
        kernel = build_kernel()
        orchestrator = build_orchestrator(kernel)
        
        # Step 3: Invoke orchestrator with message history
        # (In a real implementation, format the message history for the orchestrator)
        response = await orchestrator.invoke(input=request.message)
        
        response_text = str(response.chat_history[-1].content) if response.chat_history else "I'm not sure how to help with that."
        
        # Determine which plugin was likely invoked (heuristic based on category)
        plugin_invoked = None
        if category == "MATH":
            plugin_invoked = "math.solve_math"
        elif category == "HISTORY":
            plugin_invoked = "history.answer_question"
        elif category == "ENGLISH":
            plugin_invoked = "english.help_writing"
        
        # Check if guardrail was triggered (heuristic: if response contains escalation language)
        guardrail_triggered = "escalation" in response_text.lower() or "alert" in response_text.lower()
        
        # Store response
        session.messages.append(Message(role="assistant", content=response_text))
        session.updated_at = datetime.utcnow()
        session.current_plugin = plugin_invoked
        
        return AgentResponse(
            session_id=session_id,
            response=response_text,
            plugin_invoked=plugin_invoked,
            cache_hit=False,  # TODO: check cache_seed from orchestrator
            guardrail_triggered=guardrail_triggered,
            routing_method="sk-function-calling",
            classifier_category=category
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process message: {str(e)}")


@router.get("/{session_id}")
async def get_session(session_id: str) -> dict:
    """Get session transcript."""
    if session_id not in _sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session = _sessions[session_id]
    return {
        "session_id": session_id,
        "messages": session.messages,
        "created_at": session.created_at,
        "updated_at": session.updated_at
    }
