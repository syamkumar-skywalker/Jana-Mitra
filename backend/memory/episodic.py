"""
Multi-Layer Memory System - Episodic Memory
===========================================
Replicates cognitive "experience retrieval" by mapping specific conversation 
turn outcomes into a semantic index for subsequent RAG matching.
"""
import json
import logging
from pathlib import Path
from typing import List

from config.settings import settings
from memory.schemas import EpisodicLog

logger = logging.getLogger(__name__)

class EpisodicMemory:
    """An interaction logger and vector-equivalent chronological datastore."""
    
    def __init__(self):
        self._store_path = Path(settings.backend_dir) / "episodic_memory.json"
        self._logs: List[dict] = self._load()
        
    def _load(self) -> List[dict]:
        if self._store_path.exists():
            try:
                return json.loads(self._store_path.read_text(encoding="utf-8"))
            except Exception as e:
                logger.error("Failed to load prior Episodic nodes: %s", e)
        return []
        
    def _save(self):
        try:
            self._store_path.write_text(json.dumps(self._logs, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error("Failed to commit Episodic node block: %s", e)
            
    def log_interaction(self, input_query: str, refined_prompt: str, agent: str, outcome: str, success: bool):
        """Snapshots a perfect causal loop from query to finalized outcome state."""
        log = EpisodicLog(
            input_query=input_query,
            refined_prompt=refined_prompt,
            agent_used=agent,
            outcome=outcome,
            success=success
        )
        self._logs.append(log.model_dump())
        
        # Prevent indefinite array memory leak
        if len(self._logs) > 5000:
            self._logs = self._logs[-5000:]
            
        self._save()
        logger.debug("Episodic transaction node created => Agent: %s, Succ: %s", agent, success)
        
    def get_recent_successful_episodes(self, limit: int = 3) -> List[EpisodicLog]:
        """Provides raw zero-shot prompt injection templates to the Contextual Reasoner."""
        successes = [EpisodicLog(**L) for L in self._logs if L.get("success") is True]
        successes.sort(key=lambda x: x.timestamp, reverse=True)
        return successes[:limit]
