"""
Tutor workflow using HandoffBuilder.
Declares the topology: triage → specialists (math, history, english, escalation).
"""
import logging
from agent_framework.orchestrations import HandoffBuilder

logger = logging.getLogger(__name__)


def build_tutor_workflow(
    triage_agent,
    math_agent,
    history_agent,
    english_agent,
    escalation_agent,
):
    """
    Build the student tutor workflow topology.
    
    Topology:
      student input
        ↓
      triage_agent (routes)
        ↓
    [math_agent | history_agent | english_agent | escalation_agent]
        ↓
      student response
    
    Termination: when conversation ends with "goodbye", "is there anything else", etc.
    """
    
    def termination_condition(conversation):
        """Check if conversation should terminate."""
        if not conversation:
            return False
        
        last_message = conversation[-1].text or ""
        termination_phrases = [
            "is there anything else",
            "good luck",
            "goodbye",
            "you're welcome",
            "have a great day",
            "thanks for your help",
        ]
        
        return any(phrase in last_message.lower() for phrase in termination_phrases)
    
    workflow = (
        HandoffBuilder(
            name="student_tutor_handoff",
            participants=[
                triage_agent,
                math_agent,
                history_agent,
                english_agent,
                escalation_agent,
            ],
            termination_condition=termination_condition,
        )
        .with_start_agent(triage_agent)
        .build()
    )
    
    logger.info("Built tutor workflow with HandoffBuilder")
    return workflow
