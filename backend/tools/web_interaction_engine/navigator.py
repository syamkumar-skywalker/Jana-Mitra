"""
Navigation Engine
==================
The high-level controller for the Web Interaction Engine.
Ties together crawling, parsing, interpreting, and state management.
"""
import logging
from typing import Tuple, Optional

from tools.web_interaction_engine.crawler import fetch_page
from tools.web_interaction_engine.parser import parse_html
from tools.web_interaction_engine.interpreter import interpret_page
from tools.web_interaction_engine.state_manager import StateManager

logger = logging.getLogger(__name__)

async def start_new_navigation(session_id: str, url: str) -> str:
    """
    Crawls a new URL and generates a guided step-by-step workflow.
    Returns the first conversational instruction.
    """
    html = await fetch_page(url)
    if not html:
        return f"ക്ഷമിക്കണം, ഈ വെബ്സൈറ്റ് ({url}) ഇപ്പോൾ പ്രവർത്തിക്കുന്നില്ല (Timeout)." # Malayalam fallback
        
    parsed = parse_html(html, url)
    if not parsed.forms and not parsed.primary_actions:
        return "ഈ പേജിൽ ഫോമുകളോ ബട്ടണുകളോ കണ്ടെത്താൻ കഴിഞ്ഞില്ല."
        
    workflow = interpret_page(parsed)
    if not workflow or not workflow.steps:
        return "ഈ വെബ്സൈറ്റിലെ വിവരങ്ങൾ വിശകലനം ചെയ്യാൻ കഴിഞ്ഞില്ല."
        
    # Lock into state
    StateManager.init_workflow(session_id, workflow, url)
    
    # Build contextual intro
    intro = f"നമുക്ക് തുടങ്ങാം. ഈ പേജ് ഒരു '{workflow.page_type}' പോർട്ടലാണ്. ഇതിന്റെ ലക്ഷ്യം: {workflow.user_goal}.\n\n"
    if workflow.required_documents:
        intro += f"ആവശ്യമായ രേഖകൾ: {', '.join(workflow.required_documents)}.\n\n"
        
    instr, step_num, total = StateManager.get_current_instruction(session_id)
    return intro + f"**Step {step_num} of {total}:** {instr}"

def handle_user_progression(session_id: str, user_intent: str) -> str:
    """
    Handles conversational responses like "done", "next", "I clicked it".
    """
    # Simply advance the step if they indicate they completed it
    advanced = StateManager.advance_step(session_id)
    if not advanced:
        StateManager.reset_session(session_id)
        return "നിങ്ങൾ എല്ലാ സ്റ്റെപ്പുകളും പൂർത്തിയാക്കി! നിങ്ങൾ വിജയകരമായി അപേക്ഷ സമർപ്പിച്ചു."
        
    instr, step_num, total = StateManager.get_current_instruction(session_id)
    return f"**Step {step_num} of {total}:** {instr}"
