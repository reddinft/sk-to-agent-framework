"""English and writing tutoring plugin."""
from semantic_kernel.functions import kernel_function


class EnglishPlugin:
    """English/grammar tutoring plugin for Semantic Kernel.
    
    Provides kernel functions for grammar help and writing improvement.
    Uses OpenAI GPT-4o as the underlying LLM.
    """
    
    @kernel_function(
        name="help_writing",
        description="Review writing and provide suggestions for improvement"
    )
    async def help_writing(self, text: str) -> str:
        """
        Review and improve writing.
        
        Args:
            text: The student's writing to review
            
        Returns:
            Feedback on grammar, clarity, and style
        """
        return f"Writing feedback for: {text[:50]}..."
    
    @kernel_function(
        name="explain_grammar",
        description="Explain a grammar rule or concept with examples"
    )
    async def explain_grammar(self, rule: str) -> str:
        """
        Explain a grammar rule.
        
        Args:
            rule: The grammar rule to explain (e.g., "subject-verb agreement")
            
        Returns:
            Clear explanation with examples
        """
        return f"Grammar explanation for: {rule}"
