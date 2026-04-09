"""
Contextual Reasoning Engine (CRE) - Schemas
===========================================
Replaces strict semantic mapping with flexible dynamic schema outputs,
adaptive clarification payloads, and reasoning traces.
"""
import time
import uuid
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ReasoningTrace(BaseModel):
    """The internal monologue of the CRE. Not exposed to user."""
    interpreted_intent: str = ""
    key_signals: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    confidence: float = 0.0

class CREOutput(BaseModel):
    """The massive structured payload output by the single LLM reasoning pass."""
    context_summary: str = ""
    dynamic_schema: Dict[str, Any] = Field(default_factory=dict, description="The structural scaffolding created on the fly (e.g. {'financials': {}, 'logistics': {}})")
    extracted_data: Dict[str, Any] = Field(default_factory=dict, description="The populated values mapped into the dynamic schema")
    missing_high_impact_info: List[str] = Field(default_factory=list)
    clarification_questions: List[str] = Field(default_factory=list)
    refined_prompt: str = ""
    reasoning_trace: ReasoningTrace = Field(default_factory=ReasoningTrace)
    agent_type: str = "scheme" # To instruct Orchestrator where to route

class UserMemory(BaseModel):
    """Cross-session persistent memory holding dynamically extracted structural metadata."""
    session_id: str
    stable_attributes: Dict[str, Any] = Field(default_factory=dict)
    preferences: Dict[str, Any] = Field(default_factory=dict)
    last_updated: float = Field(default_factory=time.time)

class FeedbackRecord(BaseModel):
    """Persistence record enabling few-shot prompt learning over time."""
    record_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    original_input: str
    generated_prompt: str
    intent: str
    agent_used: str
    success_signal: bool = False
    feedback_notes: str = ""
