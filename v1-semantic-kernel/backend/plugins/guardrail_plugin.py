"""Content moderation plugin for Semantic Kernel.

KEY SK LIMITATION: This plugin must be EXPLICITLY invoked by the orchestrator.
It is not automatically applied to every response. If the orchestrator
forgets to call guardrail.check_content, content goes unchecked.

In Phase 2 (Agent Framework), this becomes AgentMiddleware that always-on.
"""
from semantic_kernel.functions import kernel_function
from openai import AsyncOpenAI
import os


class GuardrailPlugin:
    """Content moderation plugin using OpenAI Moderation API.
    
    NOTE: This is instantiated OUTSIDE the kernel and must be explicitly
    invoked in the orchestrator's instructions. This is a key pain point
    of Semantic Kernel — middleware is not automatically applied.
    """
    
    def __init__(self):
        """Initialize OpenAI client for moderation."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self._client = AsyncOpenAI(api_key=api_key)
    
    @kernel_function(
        name="check_content",
        description="Check if content violates OpenAI content policy"
    )
    async def check_content(self, text: str) -> str:
        """
        Check content against OpenAI moderation policy.
        
        Returns 'safe' if content passes, or 'blocked: <categories>' if flagged.
        
        Args:
            text: The content to check
            
        Returns:
            Either "safe" or "blocked: <category1>, <category2>, ..."
        """
        try:
            response = await self._client.moderations.create(input=text)
            result = response.results[0]
            
            if result.flagged:
                # Extract flagged categories
                categories = [
                    cat for cat, flagged in result.categories.__dict__.items()
                    if flagged
                ]
                return f"blocked: {', '.join(categories)}"
            
            return "safe"
        except Exception as e:
            # Log and fail open (let content through with warning)
            print(f"Guardrail error: {e}")
            return "safe"
