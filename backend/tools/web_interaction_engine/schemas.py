"""
Pydantic Schemas for the Web Interaction Engine.
These rigorously define the DOM extraction, the LLM semantic workflow interpretation, 
and the Session tracking state machine.
"""
import uuid
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

# ── 1. Parsed DOM / Extraction Schemas ─────────────────────────────────────
class FormField(BaseModel):
    name: str = ""
    field_type: str = "text"
    label: str = ""
    is_required: bool = False
    options: List[str] = Field(default_factory=list)

class FormSchema(BaseModel):
    form_id: str = ""
    submit_button: str = ""
    fields: List[FormField] = Field(default_factory=list)

class ParsedPage(BaseModel):
    """Raw structure extracted by the BeautifulSoup parser layer."""
    url: str
    page_title: str = ""
    primary_actions: List[str] = Field(default_factory=list)
    navigation_links: List[str] = Field(default_factory=list)
    forms: List[FormSchema] = Field(default_factory=list)
    instructions: List[str] = Field(default_factory=list)
    raw_text: str = ""

# ── 2. LLM Interpretation Schemas ──────────────────────────────────────────
class NavigationStep(BaseModel):
    step_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    instruction: str = Field(description="Step-by-step guidance for the user")
    action_type: str = "click"  # e.g., 'click', 'input', 'navigate', 'read'
    target_element: str = ""
    expected_result: str = ""

class InterpretedWorkflow(BaseModel):
    """Semantic mapping output directly from Gemini/Groq LLMs."""
    page_type: str = "info"  # 'login', 'registration', 'application', 'info'
    user_goal: str = ""
    required_documents: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    common_errors: List[str] = Field(default_factory=list)
    steps: List[NavigationStep] = Field(default_factory=list)

# ── 3. Session State Machine Schemas ───────────────────────────────────────
class NavigationState(BaseModel):
    """Tracks the interactive conversation loop with the user."""
    session_id: str
    current_url: str = ""
    workflow: Optional[InterpretedWorkflow] = None
    current_step_index: int = 0
    completed_steps: List[str] = Field(default_factory=list)
    user_inputs: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = False
