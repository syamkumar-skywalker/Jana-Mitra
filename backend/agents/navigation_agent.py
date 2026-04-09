"""
Navigation Agent
=================
Bridges the Orchestrator's natural chat interface with the rigid state machine
of the Web Interaction Engine.
"""
import logging
from typing import Optional, List, Dict

from agents.scheme_agent import AgentResult
from models.user_profile import UserProfile
from tools.web_interaction_engine.navigator import start_new_navigation, handle_user_progression
from tools.web_interaction_engine.state_manager import StateManager

logger = logging.getLogger(__name__)

class NavigationAgent:
    AGENT_NAME = "navigation"

    async def handle(
        self,
        query: str,
        user_profile: Optional[UserProfile] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        language: str = "ml",
    ) -> AgentResult:
        logger.info("NavigationAgent handling query: '%s'", query[:80])
        
        session_id = "default_session"
        if user_profile and hasattr(user_profile, 'phone') and user_profile.phone:
            session_id = user_profile.phone

        # Determine if there's an active workflow
        state = StateManager.get_or_create_session(session_id)
        
        if state.is_active:
            # We are mid-flow, handle progression based on user intent ("done", "next")
            response_text = handle_user_progression(session_id, query)
        else:
            # We are starting a new flow. We extract target portal URL.
            url = ""
            ql = query.lower()
            if "mudra" in ql: url = "https://www.mudra.org.in/"
            elif "pmegp" in ql: url = "https://www.kviconline.gov.in/pmegp/pmegp.php"
            elif "swift" in ql: url = "https://k-swift.kerala.gov.in/"
            elif "udyam" in ql: url = "https://udyamregistration.gov.in/"
            else:
                response_text = (
                    "Please specify which portal you want to navigate (e.g. MUDRA, PMEGP, K-SWIFT, Udyam)."
                    if language == "en" else
                    "ക്ഷമിക്കണം, ഏത് വെബ്‌സൈറ്റിലാണ് നിങ്ങൾ നാവിഗേറ്റ് ചെയ്യാൻ ആഗ്രഹിക്കുന്നതെന്ന് ദയവായി വ്യക്തമാക്കുക (ഉദാഹരണത്തിന്: MUDRA, PMEGP, K-SWIFT)."
                )
                return AgentResult(
                    response_text=response_text,
                    sources=[],
                    agent_name=self.AGENT_NAME,
                    retrieval_tier="none",
                )
            
            # Spin up the Playwright Crawler -> Parser -> Interpreter pipeline
            response_text = await start_new_navigation(session_id, url)
            
            # Override response into English if requested, since the Navigator defaults to ML
            if language == "en":
                from agents.scheme_agent import _call_llm
                response_text = _call_llm(
                    f"Translate this step-by-step guidance accurately to English: {response_text}",
                    "You are a pure translator. Output only the English translation."
                )

        return AgentResult(
            response_text=response_text,
            sources=[{"document": "Live Guided Web Session", "url": state.current_url or url, "section": "Workflow Engine"}],
            agent_name=self.AGENT_NAME,
            retrieval_tier="playwright_crawler",
            confidence=1.0,
        )
