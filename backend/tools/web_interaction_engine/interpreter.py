"""
LLM Semantic Interpreter
=========================
Receives raw DOM structure (buttons, links, forms) and uses the Gemini LLM 
to deduce the actual semantic workflow of the page (e.g. Login -> Apply -> Upload).
"""
import json
import logging
from typing import Optional

from tools.web_interaction_engine.schemas import ParsedPage, InterpretedWorkflow
from agents.scheme_agent import _call_llm  # Reusing Jana Mitra's existing fallback LLM pipeline

logger = logging.getLogger(__name__)

def interpret_page(parsed_data: ParsedPage) -> Optional[InterpretedWorkflow]:
    """
    Transforms structural DOM data into a semantic action workflow.
    """
    logger.info("Interpreting DOM semantics for %s", parsed_data.url)
    
    # Dump the core structure into a tight string
    dom_payload = parsed_data.model_dump_json(exclude={"raw_text"})
    context_text = parsed_data.raw_text[:2000]  # Cap text to save tokens
    
    sys_prompt = """You are a Web Accessibility & Navigation AI.
Your task is to analyze the raw DOM structure of a government website and map it to a linear, step-by-step workflow that an elderly citizen can follow.
You MUST output ONLY valid JSON matching this exact schema:
{
  "page_type": "login" | "registration" | "application" | "info",
  "user_goal": "A short summary of what this page lets the user do",
  "required_documents": ["list of strings", ...],
  "warnings": ["list of strings", ...],
  "common_errors": ["list of strings", ...],
  "steps": [
    {
      "instruction": "Simple conversational instruction (e.g. 'Click on the Apply Online button')",
      "action_type": "click" | "input" | "navigate" | "read",
      "target_element": "The exact button text, link text, or form label to interact with",
      "expected_result": "What should happen after (e.g. 'A form will open')"
    }
  ]
}

CRITICAL RULES:
1. Base steps ONLY on the actionable elements provided in the DOM JSON. Do not hallucinate buttons.
2. Group form fields into simple, logical instructions (e.g. "Fill out the Personal Details form including Name and Aadhaar").
3. NEVER return markdown formatting like ```json. Return raw JSON string only.
"""

    prompt = f"""URL: {parsed_data.url}
    
CONTEXT TEXT:
{context_text}

RAW DOM ELEMENTS:
{dom_payload}

Generate the JSON workflow mapping."""
    
    response_text = _call_llm(prompt, sys_prompt)
    if not response_text:
        return None
        
    try:
        # Strip potential markdown fences if the LLM misbehaved
        clean_json = response_text.replace("```json", "").replace("```", "").strip()
        data = json.loads(clean_json)
        workflow = InterpretedWorkflow(**data)
        logger.info("Successfully interpreted workflow with %d steps", len(workflow.steps))
        return workflow
    except Exception as exc:
        logger.error("Failed to parse LLM JSON into InterpretedWorkflow: %s", exc)
        return None
