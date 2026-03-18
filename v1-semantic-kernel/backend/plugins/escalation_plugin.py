"""Escalation plugin for alerting human teachers."""
import logging
from semantic_kernel.functions import kernel_function

logger = logging.getLogger(__name__)


class EscalationPlugin:
    """Escalation plugin for notifying human teachers.
    
    Logs escalations when:
    - Content violates policy (guardrail flagged it)
    - Question is outside scope
    - Student needs specialized help
    """
    
    @kernel_function(
        name="alert_teacher",
        description="Alert a human teacher when content is inappropriate or question is outside scope"
    )
    async def alert_teacher(self, reason: str, student_message: str) -> str:
        """
        Alert a human teacher.
        
        Args:
            reason: Why we're escalating (e.g., "blocked: violence, harassment")
            student_message: The student's message that triggered escalation
            
        Returns:
            Confirmation message to send to student
        """
        # Log the escalation
        logger.warning(
            f"ESCALATION | Reason: {reason} | Message: {student_message}"
        )
        
        # Return confirmation to student
        return (
            f"I've alerted a human teacher about this. Reason: {reason}. "
            "A teacher will join shortly to help."
        )
