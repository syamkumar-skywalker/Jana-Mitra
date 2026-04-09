"""
Multi-Layer Memory System - Long-Term Memory
============================================
The permanent biographical foundation of Jana Mitra. Simulates an overarching 
PostgreSQL/NoSQL hierarchical datastore using persistent disk structures, 
acting independently of volatile browser sessions.
"""
import json
import logging
import time
from pathlib import Path
from typing import Dict, Any

from config.settings import settings
from memory.schemas import UserProfileMemory

logger = logging.getLogger(__name__)

class LongTermMemory:
    """Manages secure, deep-merging structured biographical records."""
    
    def __init__(self):
        # Sandboxed alongside core system configuration
        self._store_path = Path(settings.backend_dir) / "long_term_memory.json"
        self._memories: Dict[str, dict] = self._load()
        
    def _load(self) -> Dict[str, dict]:
        if self._store_path.exists():
            try:
                data = json.loads(self._store_path.read_text(encoding="utf-8"))
                return data
            except Exception as e:
                logger.error("Failed to load secure LTM footprint: %s", e)
        return {}
        
    def _save(self):
        try:
            self._store_path.write_text(json.dumps(self._memories, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error("Failed to sequence LTM footprint to disk: %s", e)
            
    def get_user_memory(self, user_id: str) -> UserProfileMemory:
        """Extracts the permanent semantic profile. Yields default if anonymous."""
        if not user_id or user_id == "anonymous":
            return UserProfileMemory(user_id="anonymous")
            
        data = self._memories.get(user_id)
        if data:
            return UserProfileMemory(**data)
        return UserProfileMemory(user_id=user_id)
        
    def update_user_memory(self, user_id: str, new_data: Dict[str, Any]):
        """Runs a massive deep-merge conflict resolution across multiple implicit dict branches."""
        if not user_id or user_id == "anonymous":
            return
            
        mem = self.get_user_memory(user_id)
        
        # 1. Seamless branch fusion for stable entity maps
        stable = mem.stable_attributes
        new_stable = new_data.get("stable_attributes", {})
        
        for category, kvs in new_stable.items():
            if isinstance(kvs, dict):
                if category not in stable:
                    stable[category] = {}
                stable[category].update(kvs)
            else:
                stable[category] = kvs
                
        # 2. Preference resolution 
        mem.preferences.update(new_data.get("preferences", {}))
        
        # 3. Textual historical cascading 
        inc_summary = new_data.get("history_summary", "")
        if inc_summary:
            mem.history_summary += "\n" + inc_summary
            
        mem.last_updated = time.time()
        
        self._memories[user_id] = mem.model_dump()
        self._save()
        logger.info("Long-Term Memory efficiently synchronized for user cluster %s", user_id)
