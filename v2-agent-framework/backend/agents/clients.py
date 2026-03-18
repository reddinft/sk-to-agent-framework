"""
Chat client factories for OpenAI and Anthropic.
Used to build agents with the Agent Framework.
"""
import os
from agent_framework.openai import OpenAIChatClient
from agent_framework.anthropic import AnthropicClient


def create_openai_client() -> OpenAIChatClient:
    """Create OpenAI chat client from env."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set")
    return OpenAIChatClient(api_key=api_key)


def create_anthropic_client() -> AnthropicClient:
    """Create Anthropic chat client from env."""
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set")
    return AnthropicClient(api_key=api_key)
