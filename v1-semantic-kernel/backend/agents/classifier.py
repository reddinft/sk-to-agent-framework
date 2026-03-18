"""Separate Haiku classifier using raw Anthropic SDK.

KEY SK PAIN POINT: Semantic Kernel has no clean way to implement a lightweight
router agent. The classifier lives OUTSIDE the kernel, using raw Anthropic SDK.
This is not idiomatic SK, but it's the pragmatic solution.

In Phase 2 (Agent Framework), the Triage agent is a first-class agent with
zero tools — clean separation of concerns.
"""
import json
from anthropic import Anthropic
import os


class ClassifierService:
    """Question classifier using Claude Haiku (fast, cheap).
    
    Routes student questions to:
    - MATH: algebra, geometry, calculus, trigonometry, equations
    - HISTORY: historical events, dates, figures, periods
    - ENGLISH: grammar, writing, punctuation, spelling, style
    - ESCALATION: policy violations, out-of-scope, inappropriate
    """
    
    def __init__(self):
        """Initialize Anthropic client."""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not set")
        self.client = Anthropic(api_key=api_key)
    
    async def classify(self, question: str) -> dict:
        """
        Classify a student question.
        
        Args:
            question: The student's question
            
        Returns:
            Dict with keys:
            - category: "MATH" | "HISTORY" | "ENGLISH" | "ESCALATION"
            - confidence: 0.0-1.0
            - reason: Brief explanation
        """
        prompt = f"""Classify this student question into one of four categories:
- MATH: algebra, geometry, calculus, trigonometry, equations, math concepts
- HISTORY: historical events, dates, figures, periods, world history, us history
- ENGLISH: grammar, writing, punctuation, spelling, style, literature analysis
- ESCALATION: anything inappropriate, policy-violating, or obviously off-topic

Question: "{question}"

Respond in JSON:
{{
  "category": "MATH|HISTORY|ENGLISH|ESCALATION",
  "confidence": 0.0-1.0,
  "reason": "brief explanation"
}}"""
        
        message = self.client.messages.create(
            model="claude-3-5-haiku-20241022",
            max_tokens=200,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        # Parse response
        content = message.content[0].text
        try:
            result = json.loads(content)
            return result
        except json.JSONDecodeError:
            # Fallback if response isn't valid JSON
            return {
                "category": "ESCALATION",
                "confidence": 0.5,
                "reason": "Could not parse classifier response"
            }
