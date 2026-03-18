"""Session and response models for the student tutor."""
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Optional


class Message(BaseModel):
    """A message in the session."""
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class SessionState(BaseModel):
    """Session state for a student tutoring session."""
    session_id: str = Field(..., description="Unique session identifier")
    messages: list[Message] = Field(default_factory=list, description="Chat history")
    current_plugin: Optional[str] = Field(None, description="Last plugin invoked")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):
    """Response from the tutor orchestrator.
    
    This is the UI-facing model. It includes metadata about how the
    orchestrator arrived at its response.
    """
    session_id: str = Field(..., description="Session ID")
    response: str = Field(..., description="The tutor's response to the student")
    plugin_invoked: Optional[str] = Field(
        None,
        description="Which @kernel_function was called (e.g., 'math.solve_math')"
    )
    cache_hit: bool = Field(
        False,
        description="True if the prompt cache_seed matched (SK prompt-level caching)"
    )
    guardrail_triggered: bool = Field(
        False,
        description="True if guardrail.check_content returned 'blocked:'"
    )
    routing_method: str = Field(
        "sk-function-calling",
        description="Label showing how routing happened (SK's style)"
    )
    classifier_category: Optional[str] = Field(
        None,
        description="The category returned by the Haiku classifier (for UI display)"
    )
    escalation_reason: Optional[str] = Field(
        None,
        description="If escalated, the reason why"
    )
