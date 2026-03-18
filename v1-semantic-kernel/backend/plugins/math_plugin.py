"""Math tutoring plugin."""
from semantic_kernel.functions import kernel_function


class MathPlugin:
    """Math tutoring plugin for Semantic Kernel.
    
    Provides kernel functions for solving math problems and explaining concepts.
    Uses OpenAI GPT-4o as the underlying LLM.
    """
    
    @kernel_function(
        name="solve_math",
        description="Answer a math question and solve equations step by step"
    )
    async def solve_math(self, question: str) -> str:
        """
        Solve a math problem.
        
        Args:
            question: The math question from the student
            
        Returns:
            Step-by-step solution to the math problem
        """
        # The orchestrator will invoke this via SK's function calling
        # The LLM will use this description to decide when to call it
        return f"Math solution for: {question}"
    
    @kernel_function(
        name="explain_concept",
        description="Explain a math concept step by step with examples"
    )
    async def explain_concept(self, concept: str) -> str:
        """
        Explain a math concept.
        
        Args:
            concept: The math concept to explain (e.g., "quadratic equations")
            
        Returns:
            Detailed explanation with examples
        """
        return f"Math concept explanation for: {concept}"
