"""
Multi-Layer Memory System - Schemas
===================================
Structural constraints defining the payload bounds for 
Short-Term semantic windows, Long-Term secure biographical profiles, 
and Episodic experience logs.
"""
import time
import uuid
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class ShortTermContext(BaseModel):
    """Temporary sliding window for live conversational tracking."""
    session_id: str
    current_goal: str = ""
    extracted_entities: Dict[str, Any] = Field(default_factory=dict)
    last_interactions: List[Dict[str, str]] = Field(default_factory=list)
    last_updated: float = Field(default_factory=time.time)

class UserProfileMemory(BaseModel):
    """Persistent, cross-session secure semantic mapping for an individual user."""
    user_id: str
    stable_attributes: Dict[str, Any] = Field(default_factory=dict, description="Facts confidently inferred (e.g. business type, location).")
    preferences: Dict[str, Any] = Field(default_factory=dict, description="User configuration overrides.")
    history_summary: str = Field(default="", description="Cascading summary of massive historical conversations.")
    last_updated: float = Field(default_factory=time.time)
    
    # Internal privacy flag
    contains_sensitive_data: bool = False

class EpisodicLog(BaseModel):
    """A granular interaction signature recorded for future generative replication."""
    episode_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: float = Field(default_factory=time.time)
    input_query: str
    refined_prompt: str
    agent_used: str
    outcome: str = ""
    success: bool = False
