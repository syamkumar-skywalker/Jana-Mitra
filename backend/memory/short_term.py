"""
Multi-Layer Memory System - Short-Term Memory
=============================================
Manages ephemeral, high-speed context mapping. Replaces the massive overhead 
of dumping the entire conversational string array directly into the LLM.
"""
import time
import logging
from typing import Dict, Any, Optional
from memory.schemas import ShortTermContext

logger = logging.getLogger(__name__)

class ShortTermMemory:
    """Session-based memory dict with auto-expiration mechanics."""
    
    def __init__(self, ttl_seconds: int = 3600):
        # In-memory dictionary. For a deployed cluster, replace this with direct Redis calls.
        self._store: Dict[str, ShortTermContext] = {}
        self.ttl = ttl_seconds
        
    def init_session(self, session_id: str) -> ShortTermContext:
        """Hydrates a fast access channel for the sliding contextual window."""
        if session_id not in self._store:
            self._store[session_id] = ShortTermContext(session_id=session_id)
        return self._store[session_id]
        
    def update_session(self, session_id: str, data: Dict[str, Any]):
        """Pushes discrete updates (e.g. goals, new chat turns) into the active session."""
        ctx = self.init_session(session_id)
        
        if "current_goal" in data and data["current_goal"]:
            ctx.current_goal = data["current_goal"]
            
        if "extracted_entities" in data:
            ctx.extracted_entities.update(data["extracted_entities"])
            
        if "new_interaction" in data:
            ctx.last_interactions.append(data["new_interaction"])
            # Hard limit: track only the last 5 turns to prevent quadratic context inflation
            ctx.last_interactions = ctx.last_interactions[-5:]
            
        ctx.last_updated = time.time()
        self._store[session_id] = ctx
        
    def get_session_context(self, session_id: str) -> Optional[ShortTermContext]:
        """Fetches the state mapping if it hasn't expired."""
        ctx = self._store.get(session_id)
        if not ctx:
            return None
            
        if time.time() - ctx.last_updated > self.ttl:
            logger.debug("Short-Term Memory mapping for session %s expired (TTL > %ds)", session_id, self.ttl)
            del self._store[session_id]
            return None
            
        return ctx
