"""
Multi-Layer Memory System - Episodic Retrieval
==============================================
Exposes vectors simulating a deeper semantic trace across known historical parameters.
"""
import logging
from typing import List
from memory.episodic import EpisodicMemory
from memory.schemas import EpisodicLog

logger = logging.getLogger(__name__)

class MemoryRetrieval:
    def __init__(self):
        self._episodic = EpisodicMemory()
        
    def fetch_similar_experiences(self, limit: int = 3) -> List[EpisodicLog]:
        """
        Retrieves successful past interactions.
        For a production system heavily dependent on Qdrant, this fires a vector similarity
        query embedding the user's explicit question to pull semantically mapped problem
        resolution templates.
        """
        # Right now we extract chronological peaks from the Episodic tracking
        return self._episodic.get_recent_successful_episodes(limit=limit)
