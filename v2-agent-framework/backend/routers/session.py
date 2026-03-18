"""
Session management API routes — v2 Agent Framework.

WorkflowEvent types from MAF RC4:
  "started"     — workflow began
  "output"      — executor yielded final output: event.data has .messages[]
  "status"      — state change (IN_PROGRESS, IDLE, etc.)
  "request_info"— agent requested user input (multi-turn)
  "failed"      — workflow error

HandoffSentEvent is emitted from the HandoffBuilder executor separately.
"""
import logging
import uuid
from datetime import datetime, timezone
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

SESSIONS: Dict[str, Dict[str, Any]] = {}


def _extract_text(event_data) -> str:
    """Safely extract text from a WorkflowEvent output data (AgentResponse)."""
    if event_data is None:
        return ""
    # AgentResponse.text is the canonical single-string accessor
    if hasattr(event_data, "text") and event_data.text:
        return event_data.text
    # Fallback: walk messages manually
    if hasattr(event_data, "messages"):
        parts = []
        for msg in event_data.messages:
            if hasattr(msg, "text") and msg.text:
                parts.append(msg.text)
            elif hasattr(msg, "contents"):
                for c in msg.contents:
                    if hasattr(c, "text") and c.text:
                        parts.append(c.text)
        return " ".join(parts)
    return ""


async def _run_workflow(workflow, message: str) -> tuple[str, str, bool]:
    """
    Run the workflow for one user message.
    Returns (response_text, current_agent, cache_hit).
    """
    response_text = ""
    current_agent = "triage_agent"
    cache_hit = False

    async for event in workflow.run(message, stream=True):
        etype = getattr(event, "type", None)

        if etype == "output":
            text = _extract_text(getattr(event, "data", None))
            if text:
                response_text += text  # streaming updates arrive token-by-token
            # Track which executor (agent) produced this output
            executor_id = getattr(event, "executor_id", None)
            if executor_id:
                current_agent = executor_id

        elif etype == "handoff_sent":
            data = getattr(event, "data", None)
            if data and hasattr(data, "target"):
                current_agent = data.target
                logger.info(f"Handoff: {getattr(data, 'source', '?')} → {data.target}")

        elif etype == "failed":
            details = getattr(event, "data", "unknown error")
            raise RuntimeError(f"Workflow failed: {details}")

        # Detect cache hit via executor_id naming convention
        if "cache" in str(getattr(event, "executor_id", "")).lower():
            cache_hit = True

    return response_text, current_agent, cache_hit


@router.post("/start", response_model=SessionResponse)
async def start_session(request: SessionRequest, workflow=None):
    """Start a new tutoring session."""
    if workflow is None:
        raise HTTPException(status_code=500, detail="Workflow not initialized")

    session_id = str(uuid.uuid4())

    try:
        response_text, current_agent, cache_hit = await _run_workflow(
            workflow, request.initial_message
        )

        SESSIONS[session_id] = {
            "student_name": request.student_name,
            "created_at": datetime.now(timezone.utc),
            "messages": [
                MessageModel(role="student", text=request.initial_message),
                MessageModel(role="agent", agent_name=current_agent, text=response_text),
            ],
            "current_agent": current_agent,
            "workflow": workflow,
        }

        logger.info(f"Session {session_id} started for {request.student_name}, agent={current_agent}")

        return SessionResponse(
            session_id=session_id,
            agent_response=response_text,
            current_agent=current_agent,
            cache_hit=cache_hit,
        )

    except Exception as e:
        logger.error(f"Failed to start session: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to start session: {str(e)}")


@router.post("/message", response_model=SessionResponse)
async def send_message(session_id: str, message: str):
    """Send a message to an active session."""
    if session_id not in SESSIONS:
        raise HTTPException(status_code=404, detail="Session not found")

    session = SESSIONS[session_id]
    workflow = session["workflow"]

    try:
        response_text, current_agent, cache_hit = await _run_workflow(workflow, message)

        session["messages"].extend([
            MessageModel(role="student", text=message),
            MessageModel(role="agent", agent_name=current_agent, text=response_text),
        ])
        session["current_agent"] = current_agent

        logger.info(f"Session {session_id}: agent={current_agent}, cache_hit={cache_hit}")

        return SessionResponse(
            session_id=session_id,
            agent_response=response_text,
            current_agent=current_agent,
            cache_hit=cache_hit,
        )

    except Exception as e:
        logger.error(f"Failed to send message: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to send message: {str(e)}")


@router.get("/{session_id}", response_model=SessionTranscriptResponse)
async def get_session(session_id: str):
    """Get full transcript."""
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
