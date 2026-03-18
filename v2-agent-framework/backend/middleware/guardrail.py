"""
Moderation guardrail middleware (AgentMiddleware pattern).

KEY DIFFERENCE from v1 Semantic Kernel:
  v1: GuardrailPlugin — @kernel_function, must be explicitly called in orchestrator instructions
  v2: AgentMiddleware — always-on, attached at agent construction, runs on every response

MAF streaming pattern:
  After call_next(), context.result is a ResponseStream for streaming agents.
  Do NOT materialise the stream directly (breaks the pipeline).
  Instead: attach a result_hook via context.result.with_result_hook().
  The hook receives the final AgentResponse after stream completion and can return a modified one.
"""
import logging
from typing import Awaitable, Callable
from openai import AsyncOpenAI
from agent_framework import AgentMiddleware, AgentContext, AgentResponse
from agent_framework._types import ResponseStream

logger = logging.getLogger(__name__)

SAFE_FALLBACK = (
    "I apologize, but I'm unable to respond to that. "
    "Please rephrase your question or ask about another topic. "
    "If you have concerns, I can connect you with a human teacher."
)


def _extract_text_from_response(response: AgentResponse) -> str:
    """Extract plain text from an AgentResponse."""
    if not hasattr(response, "messages"):
        return ""
    parts = []
    for msg in response.messages:
        if hasattr(msg, "text") and msg.text:
            parts.append(msg.text)
        elif hasattr(msg, "contents"):
            for c in msg.contents:
                if hasattr(c, "text") and c.text:
                    parts.append(c.text)
    return " ".join(parts)


class ModerationGuardrailMiddleware(AgentMiddleware):
    """
    Always-on content moderation. Runs on EVERY agent response automatically.
    Attached via: client.as_agent(..., middleware=[ModerationGuardrailMiddleware()])
    No orchestrator instruction needed.
    """

    def __init__(self):
        self._client = AsyncOpenAI()

    async def _check_and_maybe_replace(self, response: AgentResponse) -> AgentResponse:
        """Result hook — called after stream finalises with the complete AgentResponse."""
        output_text = _extract_text_from_response(response)
        if not output_text:
            return response

        try:
            mod = await self._client.moderations.create(
                input=output_text,
                model="omni-moderation-latest",
            )
            if mod.results[0].flagged:
                flagged = [
                    cat for cat, val in mod.results[0].categories.__dict__.items() if val
                ]
                logger.warning(f"GUARDRAIL blocked output — categories: {flagged}")
                from agent_framework import Message
                return AgentResponse(
                    messages=[Message("assistant", [SAFE_FALLBACK])]
                )
        except Exception as e:
            logger.error(f"Moderation check failed (fail-open): {e}")

        return response

    async def process(
        self,
        context: AgentContext,
        call_next: Callable[[], Awaitable[None]],
    ) -> None:
        # Run the agent
        await call_next()

        result = context.result
        if result is None:
            return

        if isinstance(result, ResponseStream):
            # Streaming path: attach hook that runs after stream is consumed
            result.with_result_hook(self._check_and_maybe_replace)
        else:
            # Non-streaming path: check and replace directly
            context.result = await self._check_and_maybe_replace(result)
