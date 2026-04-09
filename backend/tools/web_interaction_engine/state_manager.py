"""
Web Interaction State Manager
==============================
Maintains active navigation sessions in-memory. Designed to seamlessly upgrade 
to Redis simply by swapping the dict for a redis hash if persistence is required.
"""
import logging
from typing import Dict, Optional, Tuple

from tools.web_interaction_engine.schemas import NavigationState, InterpretedWorkflow

logger = logging.getLogger(__name__)

# Fallback in-memory session tracking
_active_sessions: Dict[str, NavigationState] = {}

class StateManager:
    """Manages the interactive navigation sessions for the user."""
    
    @classmethod
    def get_or_create_session(cls, session_id: str) -> NavigationState:
        if session_id not in _active_sessions:
            logger.info("Creating new web navigation session for: %s", session_id)
            _active_sessions[session_id] = NavigationState(session_id=session_id)
        return _active_sessions[session_id]

    @classmethod
    def save_session(cls, state: NavigationState) -> None:
        _active_sessions[state.session_id] = state

    @classmethod
    def init_workflow(cls, session_id: str, workflow: InterpretedWorkflow, current_url: str) -> None:
        """Lock in a new dynamic workflow mapped by the interpreter."""
        state = cls.get_or_create_session(session_id)
        state.workflow = workflow
        state.current_url = current_url
        state.current_step_index = 0
        state.completed_steps = []
        state.is_active = True
        cls.save_session(state)
        logger.info("Session %s bound to new guided workflow with %d steps.", session_id, len(workflow.steps))
        
    @classmethod
    def advance_step(cls, session_id: str) -> bool:
        """
        Advance the state machine pointer.
        Returns False if the workflow is completely finished.
        """
        state = cls.get_or_create_session(session_id)
        if not state.workflow or not state.is_active:
            return False
            
        current_len = len(state.workflow.steps)
        if state.current_step_index < current_len - 1:
            step_id = state.workflow.steps[state.current_step_index].step_id
            state.completed_steps.append(step_id)
            state.current_step_index += 1
            cls.save_session(state)
            return True
        else:
            state.is_active = False
            cls.save_session(state)
            logger.info("Guided session %s has reached the end of the workflow.", session_id)
            return False

    @classmethod
    def get_current_instruction(cls, session_id: str) -> Tuple[Optional[str], int, int]:
        """
        Retrieves the exact string the NavigationAgent should say next.
        Returns (Instruction_string, current_step_num, total_step_num).
        """
        state = cls.get_or_create_session(session_id)
        if state.workflow and state.is_active and state.current_step_index < len(state.workflow.steps):
            instr = state.workflow.steps[state.current_step_index].instruction
            return (instr, state.current_step_index + 1, len(state.workflow.steps))
        return (None, 0, 0)

    @classmethod
    def reset_session(cls, session_id: str) -> None:
        """Purge the active guide."""
        if session_id in _active_sessions:
            del _active_sessions[session_id]
            logger.info("Navigation session destroyed for: %s", session_id)
