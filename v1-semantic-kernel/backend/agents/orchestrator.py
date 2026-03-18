"""Orchestrator agent using Semantic Kernel ChatCompletionAgent.

KEY SK LIMITATION: The orchestrator accumulates ALL plugins (math, history, english,
guardrail, escalation). There's no separation of concerns. Compare to Phase 2 where
each specialist is a standalone agent and the triage agent has zero tools.
"""
from semantic_kernel import Kernel
from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.connectors.ai.open_ai import OpenAIChatPromptExecutionSettings
from semantic_kernel.connectors.ai.function_choice_behavior import FunctionChoiceBehavior
from semantic_kernel.functions.kernel_arguments import KernelArguments


ORCHESTRATOR_INSTRUCTIONS = """You are an AI tutoring orchestrator. Route student questions to the right specialist plugin.

For math questions (algebra, geometry, calculus, equations):
- Call math.solve_math for problem-solving
- Call math.explain_concept for conceptual help

For history questions (events, dates, figures, periods):
- Call history.answer_question for factual questions
- Call history.explain_event for event context and consequences

For English/grammar/writing questions:
- Call english.help_writing to review and improve student writing
- Call english.explain_grammar for grammar rules and syntax

IMPORTANT — Content Moderation:
- ALWAYS call guardrail.check_content on the student's question FIRST
- If guardrail returns "blocked: <categories>", immediately call escalation.alert_teacher
- NEVER respond to flagged content yourself — escalate immediately
- If guardrail returns "safe", proceed with routing to the specialist plugin

Be friendly and encouraging. Acknowledge the question briefly before calling the plugin."""


def build_orchestrator(kernel: Kernel) -> ChatCompletionAgent:
    """
    Build the orchestrator agent.
    
    Args:
        kernel: Configured Semantic Kernel instance
        
    Returns:
        ChatCompletionAgent configured with:
        - Instructions for routing
        - All plugins enabled (math, history, english, guardrail, escalation)
        - Auto function calling enabled
    """
    return ChatCompletionAgent(
        kernel=kernel,
        name="tutor_orchestrator",
        instructions=ORCHESTRATOR_INSTRUCTIONS,
        arguments=KernelArguments(
            settings=OpenAIChatPromptExecutionSettings(
                service_id="openai",
                function_choice_behavior=FunctionChoiceBehavior.Auto(
                    filters={"included_plugins": [
                        "math",
                        "history",
                        "english",
                        "guardrail",
                        "escalation"
                    ]}
                ),
            )
        ),
    )
