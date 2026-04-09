"""
Multi-Layer Memory System - State Updater
=========================================
The intelligence filter mechanism. Assesses incoming logic payloads 
from the CRE and dynamically authorizes or rejects promotion to Long-Term Memory
based strictly on confidence signatures.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class MemoryUpdater:
    
    @staticmethod
    def extract_stable_facts(dynamic_schema_extracted: Dict[str, Any], confidence: float) -> Dict[str, Any]:
        """
        Filters conversational noise (e.g. "What's the weather?") from permanently
        polluting the user's JSON biography.
        """
        # Threshold bounds. A hallucination is typically ~0.3 - 0.6 confidence 
        if confidence < 0.70:
            logger.debug("MemoryUpdater bypassed schematic LTM promotion due to nominal confidence (%.2f)", confidence)
            return {}
            
        stable_facts = {}
        # Iterate over the dict mapping
        for category, data in dynamic_schema_extracted.items():
            if isinstance(data, dict):
                # Cleanse empty sets natively passed through by bad LLM structuring
                clean_data = {
                    k: v for k, v in data.items() 
                    if v and str(v).strip() != "" and str(v).lower() not in ["none", "null", "unknown", "n/a"]
                }
                if clean_data:
                    stable_facts[category] = clean_data
            else:
                if data and str(data).strip() != "" and str(data).lower() not in ["none", "null", "unknown", "n/a"]:
                    stable_facts[category] = data
                    
        return stable_facts
