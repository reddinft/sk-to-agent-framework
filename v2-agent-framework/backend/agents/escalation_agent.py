"""
Escalation agent: Routes inappropriate content or complex issues to human teacher.
For PoC: returns escalation response (no real WebSocket to teacher yet).
"""
import logging
from datetime import datetime
from .clients import create_openai_client

logger = logging.getLogger(__name__)

ESCALATION_INSTRUCTIONS = """You are a guardian agent that handles student safety and complex escalations.

When you receive a message, evaluate if it requires immediate human teacher intervention:
- Inappropriate content or harassment
- Safety concerns (self-harm, dangerous activities)
- Content clearly outside educational scope
- Urgent or emotionally sensitive issues

If escalation is warranted:
1. Acknowledge the student with empathy
2. Inform them that a human teacher is being alerted
3. Do NOT try to solve the problem yourself
4. Keep response brief and reassuring

If the issue is borderline, err on the side of escalating.
A human teacher is always available and will respond to escalations.
"""


def create_escalation_agent(client=None, middleware=None):
    """Create the escalation agent."""
    if client is None:
        client = create_openai_client()
    
    agent = client.as_agent(
        name="escalation_agent",
        instructions=ESCALATION_INSTRUCTIONS,
        middleware=middleware or [],
    )
    return agent


async def log_escalation(
    session_id: str,
    student_message: str,
    escalation_reason: str,
) -> None:
    """Log an escalation event (for future WebSocket alerting to teacher)."""
    timestamp = datetime.utcnow().isoformat()
    logger.warning(
        f"ESCALATION [{timestamp}] session={session_id} reason={escalation_reason} "
        f"student_msg={student_message[:100]}"
    )
