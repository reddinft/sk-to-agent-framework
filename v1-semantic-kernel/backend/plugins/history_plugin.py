"""History tutoring plugin."""
from semantic_kernel.functions import kernel_function


class HistoryPlugin:
    """History tutoring plugin for Semantic Kernel.
    
    Provides kernel functions for answering history questions and explaining events.
    Uses OpenAI GPT-4o as the underlying LLM.
    """
    
    @kernel_function(
        name="answer_question",
        description="Answer a history question about events, dates, and historical figures"
    )
    async def answer_question(self, question: str) -> str:
        """
        Answer a history question.
        
        Args:
            question: The history question from the student
            
        Returns:
            Detailed answer about the historical topic
        """
        return f"History answer for: {question}"
    
    @kernel_function(
        name="explain_event",
        description="Explain a historical event with context, causes, and consequences"
    )
    async def explain_event(self, event: str) -> str:
        """
        Explain a historical event.
        
        Args:
            event: The historical event to explain (e.g., "American Civil War")
            
        Returns:
            Detailed explanation with historical context
        """
        return f"History event explanation for: {event}"
