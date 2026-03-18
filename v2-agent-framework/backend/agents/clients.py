"""
Chat client factories for OpenAI and Anthropic.
Used to build agents with the Agent Framework.
"""
import os
from agent_framework.openai import OpenAIChatClient
from agent_framework.anthropic import AnthropicClient


def create_openai_client(model_id: str = "gpt-4o") -> OpenAIChatClient:
    """Create OpenAI chat client from env."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")
    return OpenAIChatClient(
        api_key=api_key,
        model_id=os.getenv("OPENAI_CHAT_MODEL_ID", model_id),
    )


def create_anthropic_client(model_id: str = "claude-sonnet-4-5") -> AnthropicClient:
    """Create Anthropic chat client from env."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set")
    return AnthropicClient(
        api_key=api_key,
        model_id=os.getenv("ANTHROPIC_CHAT_MODEL_ID", model_id),
    )
