"""Prompt caching for Semantic Kernel.

KEY SK LIMITATION: SK's prompt caching uses cache_seed — identical prompts
with the same seed return cached results. This is NOT semantic caching
(similar questions don't match).

Example:
- "What is 2+2?" with cache_seed="xyz" = CACHE HIT
- "What is 2 plus 2?" with cache_seed="xyz" = CACHE MISS (different text)

In Phase 2 (Agent Framework), the SemanticCacheMiddleware uses vector
similarity (cosine ≥ 0.92), so similar questions match.
"""
import hashlib
from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior


def get_cached_settings(prompt_text: str) -> OpenAIChatPromptExecutionSettings:
    """
    Get OpenAI prompt execution settings with caching.
    
    Args:
        prompt_text: The prompt to cache (identical prompts share cache)
        
    Returns:
        OpenAIChatPromptExecutionSettings with cache_seed set
        
    Note:
        The cache_seed is deterministic — same input always gets same seed.
        This ensures identical prompts hit the cache.
    """
    # Generate deterministic cache seed from prompt
    cache_seed = hashlib.sha256(prompt_text.encode()).hexdigest()[:32]
    
    return OpenAIChatPromptExecutionSettings(
        service_id="openai",
        cache_seed=cache_seed,
        function_choice_behavior=FunctionChoiceBehavior.Auto(),
    )
