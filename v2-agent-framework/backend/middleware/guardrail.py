"""
Moderation guardrail middleware.
Runs on every agent output to check for harmful content.
Uses OpenAI moderation API.
"""
import logging
from typing import Awaitable, Callable
from openai import AsyncOpenAI
from agent_framework import AgentMiddleware, AgentContext, AgentResponse, Message

logger = logging.getLogger(__name__)


class ModerationGuardrailMiddleware(AgentMiddleware):
    """
    Middleware that checks agent output against OpenAI's moderation API.
    If flagged, replaces output with a safe message.
    Runs on EVERY agent response.
    """

    def __init__(self):
        self._client = AsyncOpenAI()

    async def process(
        self,
        context: AgentContext,
        call_next: Callable[[], Awaitable[None]],
    ) -> None:
        """Run agent, then check and potentially replace output."""
        # 1. Run the agent
        await call_next()

        # 2. Check output if present
        if context.result and context.result.messages:
            output_text = " ".join(
                m.text for m in context.result.messages if m.text
            )
            
            if output_text:
                try:
                    # Check with OpenAI moderation
                    mod_response = await self._client.moderations.create(
                        input=output_text,
                        model="omni-moderation-latest",
                    )
                    
                    if mod_response.results[0].flagged:
                        flagged_cats = [
                            cat for cat, flagged in
                            mod_response.results[0].categories.__dict__.items()
                            if flagged
                        ]
                        logger.warning(
                            f"Agent output flagged for: {flagged_cats}"
                        )
                        
                        # Replace with safe message
                        safe_message = (
                            "I apologize, but I cannot respond to that question. "
                            "Please rephrase your question or ask about another topic. "
                            "If you have concerns, I can connect you with a human teacher."
                        )
                        context.result = AgentResponse(
                            messages=[Message("assistant", [safe_message])]
                        )
                except Exception as e:
                    logger.error(f"Moderation check failed: {e}")
                    # Fail open: continue without blocking
