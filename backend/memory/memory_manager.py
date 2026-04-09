"""
Multi-Layer Memory System - Memory Manager
==========================================
The central abstraction framework controlling the Multi-Layer environment.
The Orchestrator interacts exclusively with this node. 
"""
import logging
from typing import Dict, Any, List, Optional

from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from memory.episodic import EpisodicMemory
from memory.retrieval import MemoryRetrieval
from memory.updater import MemoryUpdater

logger = logging.getLogger(__name__)

class MemoryManager:
    """Consolidated cognitive architecture."""
    
    def __init__(self):
        self.stm = ShortTermMemory()
        self.ltm = LongTermMemory()
        self.episodic = EpisodicMemory()
        self.retrieval = MemoryRetrieval()
        self.updater = MemoryUpdater()
        
    def build_context(self, session_id: str, user_id: str, current_query: str, history: List[Dict[str, str]], user_profile: Any) -> Dict[str, str]:
        """
        Synthesizes Short-Term arrays, Long-Term biographies, and Explicit Profile 
        overrides into an incredibly dense context payload for prompt manipulation.
        """
        
        # 1. Short-Term Tracker
        stm_ctx = self.stm.init_session(session_id)
        stm_str = f"Current Short Term Tracked Goal: {stm_ctx.current_goal}\n" if stm_ctx.current_goal else ""
        
        recent_history = ""
        if history:
            # We enforce array bounds
            recent_turns = history[-6:]
            recent_history = "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in recent_turns])
            
        # 2. Long-Term Biographical
        ltm_ctx = self.ltm.get_user_memory(user_id)
        ltm_str = ""
        if ltm_ctx and ltm_ctx.stable_attributes:
            for k, dict_val in ltm_ctx.stable_attributes.items():
                if isinstance(dict_val, dict):
                    ltm_str += f"[{k.upper()}]\n"
                    for sub_k, sub_v in dict_val.items():
                        ltm_str += f"  - {sub_k}: {sub_v}\n"
                else:
                    ltm_str += f"{k}: {dict_val}\n"
                    
        # 3. Explicit Profile Settings (User Dashboard configuration overrides)
        if user_profile:
            if hasattr(user_profile, 'phone') and user_profile.phone:
                ltm_str += f"\nVerified User Phone: {user_profile.phone}"
            if hasattr(user_profile, 'preferred_language') and user_profile.preferred_language:
                ltm_str += f"\nExplicitly Override System Language To: {user_profile.preferred_language}"
                
        # 4. Episodic (Cognitive Experience Lookup)
        episodes = self.retrieval.fetch_similar_experiences(limit=2)
        episodic_str = ""
        if episodes:
            episodic_str = "--- SYSTEM: EPISODIC RECALL OF PAST SUCCESSFUL INTERACTIONS ---\n"
            for ep in episodes:
                episodic_str += f"Scenario Given: {ep.input_query}\nOptimized Target Prompt Triggered: {ep.refined_prompt}\n\n"
        
        return {
            "current_input": current_query,
            "short_term_context": stm_str + recent_history.strip(),
            "long_term_context": ltm_str.strip(),
            "episodic_experiences": episodic_str.strip()
        }
        
    def update_all_layers(self, session_id: str, user_id: str, current_query: str, distiller_output: Any, response_text: str, agent_used: str, agent_memory_write: Optional[Dict[str, Any]] = None):
        """
        Disbatches live execution telemetry to all 3 independent sub-layers asynchronously
        following conversational resolution.
        """
        if not distiller_output:
            return
            
        confidence = 0.9  # Distiller runs as high-confidence explicit extraction
        extracted = {}
        if hasattr(distiller_output, 'profile_signals') and distiller_output.profile_signals:
            for k, v in distiller_output.profile_signals.model_dump().items():
                if v is not None:
                    extracted[k] = v
                    
        intent = getattr(distiller_output, 'primary_intent', 'unknown')
        refined_prompt = getattr(distiller_output, 'knowledge_probe_query', current_query)
        current_goal = getattr(distiller_output, 'need_category', '')
        
        # 1. Pipeline straight to STM (Goal updates)
        self.stm.update_session(session_id, {
            "current_goal": current_goal,
            "extracted_entities": extracted,
            "new_interaction": {"role": "user", "content": current_query}
        })
        
        # 2. Pipeline strictly filtered facts to LTM 
        stable_facts = self.updater.extract_stable_facts(extracted, confidence)
        
        # Merge in Agent's learned facts from <memory_write>
        if agent_memory_write:
            learned_facts = agent_memory_write.get("session_facts_learned", [])
            for fact in learned_facts:
                # Basic string-to-dict heuristic for stable facts if needed, 
                # or just store as a narrative list in LTM
                if "facts" not in stable_facts:
                    stable_facts["facts"] = []
                stable_facts["facts"].append(fact)

        if stable_facts:
            self.ltm.update_user_memory(user_id, {"stable_attributes": stable_facts})
            
        # 3. Snapshot telemetry block mapped straight to Episodic storage
        is_success = bool(response_text and len(response_text) > 40)
        self.episodic.log_interaction(
            input_query=current_query,
            refined_prompt=refined_prompt,
            agent=agent_used,
            outcome=response_text[:110] + "...",  # Snapshot truncation, we only want semantic context size
            success=is_success
        )
        logger.debug("MemoryManager comprehensively routed interaction state to all 3 target nodes.")
