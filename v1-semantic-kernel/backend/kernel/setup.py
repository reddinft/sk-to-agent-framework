"""Kernel factory — builds and configures the Semantic Kernel instance."""
import os
from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion
from plugins.math_plugin import MathPlugin
from plugins.history_plugin import HistoryPlugin
from plugins.english_plugin import EnglishPlugin
from plugins.guardrail_plugin import GuardrailPlugin
from plugins.escalation_plugin import EscalationPlugin


def build_kernel() -> Kernel:
    """
    Build and configure the Semantic Kernel.
    
    Registers:
    - OpenAI service for orchestrator and specialist plugins
    - Math, History, English, Guardrail, and Escalation plugins
    
    Returns:
        Kernel: Configured Semantic Kernel instance
    """
    kernel = Kernel()
    
    # Register OpenAI service
    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        raise ValueError("OPENAI_API_KEY not set in environment")
    
    kernel.add_service(
        OpenAIChatCompletion(
            service_id="openai",
            api_key=openai_key,
            ai_model_id="gpt-4o"
        )
    )
    
    # Register plugins
    kernel.add_plugin(MathPlugin(), plugin_name="math")
    kernel.add_plugin(HistoryPlugin(), plugin_name="history")
    kernel.add_plugin(EnglishPlugin(), plugin_name="english")
    kernel.add_plugin(GuardrailPlugin(), plugin_name="guardrail")
    kernel.add_plugin(EscalationPlugin(), plugin_name="escalation")
    
    return kernel
