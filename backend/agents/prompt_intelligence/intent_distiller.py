"""
Jana Mitra V2 — Intent Distiller
================================
Replaces the legacy Contextual Reasoning Engine (CRE).
Extracts user profile signals, core need, and semantic queries in a single,
blisteringly fast JSON pass before upstreaming to the Knowledge Probe.
"""

import json
import logging
from typing import Any, Dict, List

import google.generativeai as genai
from pydantic import BaseModel, Field

from config.settings import settings

logger = logging.getLogger(__name__)

# Try to use Gemini directly for fastest performance, fallback to Groq
def _call_llm_distiller(prompt: str) -> str:
    if settings.GEMINI_API_KEY:
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            logger.warning("Gemini Intent Distiller failed: %s — trying Groq", exc)

    if settings.GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=settings.GROQ_API_KEY)
            response = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,  # low temp for structured extraction
                max_tokens=1024,
            )
            return response.choices[0].message.content
        except Exception as exc:
            logger.error("Groq Intent Distiller failed: %s", exc)

    return ""


class ProfileSignals(BaseModel):
    bpl: bool | None = None
    occupation: str | None = None
    gender: str | None = None
    age_bracket: str | None = None
    caste_category: str | None = None
    geography: str | None = None

class IntentDistillerOutput(BaseModel):
    primary_intent: str = Field(description="scheme_discovery | grievance_filing | sme_guidance | application_status | document_help | navigation")
    need_category: str = Field(description="housing | agriculture | health | education | business_loan | pension | employment | machinery | other")
    urgency: str = Field(description="immediate | planning")
    profile_signals: ProfileSignals
    knowledge_probe_query: str = Field(description="Optimized semantic search string for Qdrant lookup")
    is_continuation: bool = Field(description="true if user is following up on previous topic")
    new_facts_vs_memory: str = Field(description="What is NEW in this message not already in memory")


class IntentDistiller:
    """
    Distills user queries into strongly-typed signals for the Knowledge Probe.
    """

    SYSTEM_PROMPT = """You are a precision intent extractor. You receive a citizen's message 
and extract structured signals in one pass. You do NOT generate responses.
You do NOT answer questions. You ONLY extract.

INPUT: {user_message} 
MEMORY: {session_memory_summary}

OUTPUT: Return ONLY this JSON. No prose.

{{
  "primary_intent": "scheme_discovery" | "grievance_filing" | "sme_guidance" | "application_status" | "document_help" | "navigation",
  "need_category": "housing" | "agriculture" | "health" | "education" | "business_loan" | "pension" | "employment" | "machinery" | "other: specify",
  "urgency": "immediate" | "planning",
  "profile_signals": {{
    "bpl": true | false | null,
    "occupation": "farmer" | "artisan" | "student" | "sme_owner" | "daily_wage" | "unemployed" | null,
    "gender": "male" | "female" | "other" | null,
    "age_bracket": "under_18" | "18_40" | "40_60" | "senior_60_plus" | null,
    "caste_category": "sc" | "st" | "obc" | "general" | "minority" | null,
    "geography": "Kerala district name if mentioned" | null
  }},
  "knowledge_probe_query": "Optimized semantic search string for Vector lookup. Expand Malayalam to English. (e.g. 'subsidy for purchasing agriculture harvesting machine')",
  "is_continuation": true | false,
  "new_facts_vs_memory": "What is NEW in this message not already in session memory"
}}

CRITICAL: 
- Extract ONLY what is stated or strongly implied. 
- Set null for anything not derivable from the message.
- Do not infer BPL status from occupation alone.
- "is_continuation" is true if user is following up on a previous topic.
- Expand Malayalam input to highly descriptive English keywords for the `knowledge_probe_query`.
"""

    def analyze(self, user_text: str, memory_context: str) -> IntentDistillerOutput | None:
        """
        Runs the prompt and returns verified Pydantic model.
        """
        # Ensure context defaults
        if not memory_context:
            memory_context = "No previous memory."

        prompt = self.SYSTEM_PROMPT.format(
            user_message=user_text,
            session_memory_summary=memory_context
        )

        logger.info(f"IntentDistiller executing for query: {user_text[:50]}...")
        raw_output = _call_llm_distiller(prompt)
        if not raw_output:
            logger.error("IntentDistiller return string is empty.")
            return None

        # Clean markdown wrappers if any
        clean = raw_output.strip()
        if clean.startswith("```"):
            clean = clean.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        if clean.startswith("json"):
            clean = clean[4:].strip()

        try:
            data = json.loads(clean)
            output = IntentDistillerOutput(**data)
            logger.info(f"Intent distilled successfully. Primary Intent: {output.primary_intent}")
            return output
        except Exception as exc:
            logger.error(f"Failed to parse IntentDistiller JSON output: {exc}\nRaw string: {clean}")
            return None
