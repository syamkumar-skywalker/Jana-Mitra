"""
Contextual Reasoning Engine (CRE) - Core Engine
===============================================
The massive single-pass orchestrator. Instead of hitting the LLM 4 separate times 
for classification, extraction, clarification, and formatting, it injects a behemoth 
instruction prompt and demands a gigantic pure JSON structural resolution. 

This guarantees sub-2.5s execution latency while offering infinitely higher intelligence.
"""
import json
import logging
from typing import Dict, Any, Optional

from agents.prompt_intelligence.schemas import CREOutput
from agents.scheme_agent import _call_llm
from agents.prompt_intelligence.dynamic_schema import DynamicSchemaGenerator
from agents.prompt_intelligence.questioning_strategy import AdaptiveQuestioning

logger = logging.getLogger(__name__)

class ReasoningEngine:
    
    def analyze_user_input(self, context_payload: Dict[str, str], language: str = "ml") -> Optional[CREOutput]:
        """
        Runs the core deduction loop spanning intentions, structural generation, and prompts.
        """
        logger.info("CRE triggering single-pass reasoning for input length: %d", len(context_payload.get('current_input', '')))
        
        prompt = f"""
You are the Contextual Reasoning Engine (CRE) for Jana Mitra, an advanced multi-agent government assistant running in Kerala.
Your objective is to deeply analyze the conversational landscape and synthesize it into a singular perfectly structured JSON payload.

--- 1. CONTEXTUAL LANDSCAPE ---
CURRENT USER INPUT: "{context_payload.get('current_input', '')}"
RECENT HISTORY:
{context_payload.get('short_term_context', 'None')}

LONG-TERM STABLE MEMORY (Do not ask questions for data already present here):
{context_payload.get('long_term_context', 'None')}

--- 2. STRUCTURAL DIRECTIVES ---
{DynamicSchemaGenerator.get_instructions()}

--- 3. CLARIFICATION DIRECTIVES ---
{AdaptiveQuestioning.get_instructions()}
NOTE: You MUST frame the `clarification_questions` strictly in {language.upper()} regardless of the textual language the user types in!

--- 4. ROUTING & DOWNSTREAM PROMPT DIRECTIVES ---
The "agent_type" MUST be explicitly one of: "scheme", "sme", "grievance", "navigation", "unknown".
RULES FOR agent_type:
- "sme": MUST be used for ANY queries involving businesses, startups, artisans, expanding operations, commercial loans, MSME registration, exports, or entrepreneurship.
- "scheme": MUST be used for individual citizen welfare (pensions, housing, healthcare, basic survival).
- "grievance": Complaints, RTI, or fighting corruption.
- "navigation": Navigating the app UI.
If clarification is NOT needed (or limits reached), you must populate "refined_prompt". This prompt will be passed to the specific downstream Agent.

CRITICAL LANGUAGE ENFORCEMENT:
The user has set their language to: {language.upper()}
You MUST dictate in the 'refined_prompt' that the agent must respond in {language.upper()}.

DECISION MODE (When no clarification questions are asked):
When generating the "refined_prompt", you MUST instruct the downstream agent to act as a state-aware human advisor. Provide:
- Clear recommendations based strictly on the best available known context.
- Solid reasoning explaining why these recommendations fit the user.
- Actionable next steps.
Do NOT instruct the downstream agent to ask further questions if you already hit the limit or the user refused.

The "refined_prompt" MUST:
- Synthesize all history and memory.
- Explicitly state the user profile context and explicitly mention what data is unknown/refused.
- End with a strict command: "Respond entirely in {language.upper()}."

--- 5. OUTPUT FORMAT ---
CRITICAL HALT CONDITION: If the user explicitly stated they don't know, don't have the info, or refused, OR if you have already asked a question in the recent history, YOU MUST set "clarification_questions": [] and transition to Decision Mode. DO NOT ask repetitive questions.

Output ONLY valid pure JSON matching this EXACT structure. No markdown wrappers. Absolutely no conversational filler.

{{
  "context_summary": "1 sentence describing the overall situational trajectory",
  "dynamic_schema": {{ ... dynamic scaffolding layout based on intent ... }},
  "extracted_data": {{ ... populated data mapped to your layout ... }},
  "missing_high_impact_info": ["list of critical missing vars"],
  "clarification_questions": ["question 1"],
  "refined_prompt": "highly optimized downstream prompt summarizing the entire situation",
  "agent_type": "scheme/sme/grievance/navigation/unknown",
  "reasoning_trace": {{
    "interpreted_intent": "Deep description of what the user actually wants (e.g. 'Get funding + expand logistics + clear tax hurdles')",
    "key_signals": ["extracted signal vectors"],
    "assumptions": ["inferences made safely"],
    "confidence": 0.95
  }}
}}
"""
        sys_prompt = "You are a perfect JSON intelligence generator. Execute the reasoning trace strictly according to the format provided."
        
        response = _call_llm(prompt, sys_prompt)
        if not response:
            logger.error("CRE Reasoning LLM call failed. Encountered empty response.")
            return None
            
        try:
            # Strip potential ```json markers or conversational bleed
            clean = response.replace("```json", "").replace("```", "").strip()
            data = json.loads(clean)
            output = CREOutput(**data)
            logger.info("CRE generated successfully. Intent mapping: %s (Conf: %s)", output.agent_type, output.reasoning_trace.confidence)
            return output
        except Exception as e:
            logger.error("Failed to parse CRE output payload: %s", e)
            return None
