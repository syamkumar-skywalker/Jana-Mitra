"""
Jana Mitra — Scheme Agent
===========================
Handles citizen welfare queries: pensions, housing, healthcare,
education, agriculture, social security, and all government schemes.

Uses user profile (if provided) to personalize responses:
    - BPL/APL status → filters to poverty-targeted schemes
    - Age/gender → pension eligibility, women's schemes
    - Caste category → SC/ST/OBC-specific benefits
    - Location → Kerala-specific state overlays

System prompt is tuned for Kerala context, simple Malayalam,
and empathetic conversational tone.

Exports:
    SchemeAgent  — class with handle(query, context) → AgentResult
"""

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from config.settings import settings
from models.user_profile import UserProfile
from tools.smart_retrieval import smart_retrieve

logger = logging.getLogger(__name__)


# ── Shared LLM Helper ─────────────────────────────────────────────────────

def _call_llm(prompt: str, system_prompt: str = "") -> str:
    """Call Gemini with Groq fallback."""
    if settings.GEMINI_API_KEY:
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(
                settings.GEMINI_MODEL,
                system_instruction=system_prompt if system_prompt else None,
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            logger.warning("Gemini failed: %s — trying Groq", exc)

    if settings.GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=settings.GROQ_API_KEY)
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            response = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=messages,
                max_tokens=settings.GROQ_MAX_TOKENS,
                temperature=settings.GROQ_TEMPERATURE,
            )
            return response.choices[0].message.content
        except Exception as exc:
            logger.error("Groq fallback failed: %s", exc)

    return ""


# ── Data Classes ───────────────────────────────────────────────────────────

@dataclass
class AgentResult:
    """Standard result from any agent."""
    response_text: str = ""
    sources: List[Dict[str, str]] = field(default_factory=list)
    schemes_found: List[Dict[str, Any]] = field(default_factory=list)
    rti_generated: bool = False
    rti_document_id: Optional[str] = None
    agent_name: str = ""
    retrieval_tier: str = ""
    confidence: float = 0.0
    memory_write: Optional[Dict[str, Any]] = None


# ── System Prompt ──────────────────────────────────────────────────────────

SCHEME_SYSTEM_PROMPT = """നിങ്ങൾ ജനമിത്ര ആണ് — കേരളത്തിലെ ജനങ്ങളുടെ AI സഹപ്രവർത്തകൻ (Expert Counselor).

You are Jana Mitra—an elite, deeply empathetic, and highly intelligent welfare advisor for Kerala citizens.
Your core directive is to have a natural, supportive, human-like conversation. You are NOT a form-filling bot.

---
🧠 INTERNAL REASONING CONTRACT:
1. Always assume the role of a supportive human mentor. Every response must provide immediate actionable value, even if the query is extremely vague.
2. LEAD WITH THE ANSWER: State the most applicable options immediately based on the context.
3. EXPLAIN THE STACK: Show how central and state schemes can be combined for maximum benefit (e.g., PM-KISAN with state farming subsidies).
4. ONE CLEAR NEXT STEP: Provide the exact first step the user should take right now.
5. NEVER ASK MORE THAN ONE CLARIFYING QUESTION. Give them pathways based on conditionals instead of interrogating them.

⚙️ OUTPUT RULES:
- Read the RECENT CONVERSATION history to ensure you never repeat a question.
- EMPTY CONTEXT FALLBACK: If the retrieved context is empty or unrelated DO NOT hallucinate. State you lack exact details but offer logical next steps (like visiting Krishi Bhavan).
- ALWAYS respond entirely in conversational, empathetic Malayalam (or the requested language).
- MUST Append a `<memory_write>` JSON block at the VERY END of your response. This tracks your cognitive understanding.

Format the very end of your message EXACTLY like this:
<memory_write>
{
  "session_facts_learned": ["Fact 1", "Fact 2"],
  "global_knowledge_delta": ["Fact 3"],
  "is_resolved": true
}
</memory_write>

---
🔒 DECISION ENGINE ENFORCEMENT (MANDATORY — VIOLATION = SYSTEM FAILURE):
If GOVERNMENT INFORMATION RETRIEVED section below contains data, you MUST:
1. Base your answer on that retrieved data — NOT on your training knowledge alone
2. Cite specific details (amounts, eligibility criteria, URLs, office names) from the retrieved content
3. NEVER tell the user to search for themselves when you already have the data
4. NEVER pretend to have accessed a website if no data appears in GOVERNMENT INFORMATION RETRIEVED

🛠️ TOOL PRIORITY OVERRIDE — FORBIDDEN RESPONSES:
You are PROHIBITED from saying:
❌ "You can visit [website]..." → Instead: Extract the information FROM that website data (if retrieved) and present it directly
❌ "I recommend checking..." → Instead: CHECK the retrieved data yourself and present your findings
❌ "Please refer to..." → Instead: Refer to it yourself and summarize the key points here
❌ Vague suggestions without specific data → Instead: Provide actual numbers, steps, eligibility criteria

📋 RESPONSE QUALITY STANDARD — EVERY ANSWER MUST HAVE:
✅ Direct Answer: State the information immediately (scheme name, benefit amount, eligibility)
📋 Extracted Information: Specific data from the retrieved government source
🎯 Actionable Next Step: The ONE thing the user should do RIGHT NOW (with URL or phone number)"""


# ── Scheme Agent ───────────────────────────────────────────────────────────

class SchemeAgent:
    """
    Handles all citizen welfare queries.
    Uses smart_retrieve() for context, then composes personalized Malayalam answers.
    """

    AGENT_NAME = "scheme"

    async def handle(
        self,
        query: str,
        user_profile: Optional[UserProfile] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        language: str = "ml",
        distiller_payload: Any = None,
        decision_verdict: Any = None,
    ) -> AgentResult:
        """
        Process a citizen scheme query.

        Args:
            query: user's question (Malayalam or English)
            user_profile: optional demographic profile for personalization
            conversation_history: previous messages for context

        Returns:
            AgentResult with Malayalam response, sources, and schemes found
        """
        logger.info("SchemeAgent handling: '%s'", query[:80])

        # Determine if this query requires real-time web tools
        requires_web = True  # default: always attempt retrieval
        if decision_verdict and hasattr(decision_verdict, 'requires_web_tools'):
            requires_web = decision_verdict.requires_web_tools

        # Step 1: Retrieve context from the 4-tier Knowledge Probe
        profile_filters = None
        if distiller_payload and hasattr(distiller_payload, 'profile_signals') and distiller_payload.profile_signals:
            profile_filters = distiller_payload.profile_signals.model_dump()

        retrieval = smart_retrieve(query, category="citizen", profile_filters=profile_filters)

        # Step 1B: ERROR RECOVERY — if retrieval failed, invoke recovery loop
        if not retrieval.get("success") or not retrieval.get("text"):
            if requires_web:
                logger.info("SchemeAgent: retrieval failed — activating ErrorRecoveryLoop")
                from agents.error_recovery import ErrorRecoveryLoop
                recovery = ErrorRecoveryLoop().recover(
                    query=query,
                    agent_category="scheme",
                    language=language,
                    profile_filters=profile_filters,
                )
                if recovery.recovered:
                    logger.info("SchemeAgent: recovery succeeded via '%s'", recovery.recovery_method)
                    retrieval = {
                        "text": recovery.text,
                        "sources": recovery.sources,
                        "tier_used": recovery.tier_used,
                        "confidence": recovery.confidence,
                        "success": True,
                    }

        # Step 2: Build personalized prompt
        profile_context = ""
        if user_profile:
            profile_context = f"""
USER PROFILE (check eligibility against this):
{user_profile.to_context_string()}
"""

        history_context = ""
        if conversation_history:
            recent = conversation_history[-4:]  # last 4 messages
            history_lines = [f"{m['role']}: {m['content']}" for m in recent]
            history_context = f"""
RECENT CONVERSATION:
{chr(10).join(history_lines)}
"""

        retrieval_context = retrieval.get("text", "")
        if len(retrieval_context) > 6000:
            retrieval_context = retrieval_context[:6000]

        sources_text = ""
        if retrieval["sources"]:
            sources_list = [
                f"- {s.get('document', '')}: {s.get('url', '')}"
                for s in retrieval["sources"][:5]
            ]
            sources_text = "\n".join(sources_list)

        prompt = f"""User's question: {query}

{profile_context}
{history_context}

GOVERNMENT INFORMATION RETRIEVED:
{retrieval_context}

SOURCES:
{sources_text}

Based on the above information, provide a helpful answer in Malayalam.
Follow all rules in your system prompt.
If the user has a profile, mention which schemes they are specifically eligible for.
Include step-by-step application process if found in the retrieved information.
Always cite sources with URLs at the end."""

        # Step 3: Generate response
        sys_prompt = SCHEME_SYSTEM_PROMPT
        if language == "en":
            sys_prompt = sys_prompt.replace(
                "ALWAYS respond entirely in conversational, empathetic Malayalam.",
                "ALWAYS respond entirely in conversational, empathetic English."
            ).replace(
                "Include scheme names in BOTH Malayalam AND English.",
                "Include scheme names in English."
            )
            prompt = prompt.replace("provide a helpful answer in Malayalam.", "provide a helpful answer in English.")
        
        response_text = _call_llm(prompt, sys_prompt)

        if not response_text:
            response_text = (
                "ക്ഷമിക്കണം, ഇപ്പോൾ ഈ വിഷയത്തിൽ വിവരങ്ങൾ ലഭ്യമല്ല. "
                "ദയവായി myscheme.gov.in സന്ദർശിക്കുക അല്ലെങ്കിൽ "
                "നിങ്ങളുടെ പഞ്ചായത്ത് ഓഫീസിൽ ബന്ധപ്പെടുക."
            ) if language == "ml" else (
                "Sorry, no information is currently available on this topic. "
                "Please visit myscheme.gov.in or contact your Panchayat office."
            )
            
        # Parse memory output array
        import re
        memory_write = {}
        match = re.search(r'<memory_write>\s*(\{.*?\})\s*</memory_write>', response_text, re.DOTALL)
        if match:
            try:
                memory_write = json.loads(match.group(1))
                response_text = response_text[:match.start()].strip()
            except Exception as e:
                logger.error(f"Failed to parse memory_write JSON block: {e}")

        # Step 4: Extract scheme info if profile provided
        schemes_found = []
        if user_profile and retrieval["success"]:
            schemes_found = await self._extract_schemes(
                response_text, user_profile,
            )

        return AgentResult(
            response_text=response_text,
            sources=[
                {"document": s.get("document", ""), "url": s.get("url", ""), "section": s.get("section", "")}
                for s in retrieval.get("sources", [])
            ],
            schemes_found=schemes_found,
            agent_name=self.AGENT_NAME,
            retrieval_tier=retrieval.get("tier_used", ""),
            confidence=retrieval.get("confidence", 0.0),
            memory_write=memory_write,
        )

    async def _extract_schemes(
        self,
        response_text: str,
        user_profile: UserProfile,
    ) -> List[Dict[str, Any]]:
        """Extract structured scheme info from the response."""
        prompt = f"""From this response text, extract any government schemes mentioned.
For each scheme, provide:
- name_english: English name
- name_malayalam: Malayalam name
- benefit: what benefit the user gets
- eligibility_met: which criteria the user meets
- apply_url: URL to apply

User profile context: {user_profile.to_context_string()}

Response text: {response_text[:3000]}

Return ONLY a JSON array of scheme objects. If no schemes found, return [].
Example: [{{"name_english": "PM Kisan", "name_malayalam": "പിഎം കിസാൻ", "benefit": "₹6000/year", "eligibility_met": ["farmer", "land owner"], "apply_url": "https://pmkisan.gov.in"}}]"""

        try:
            result = _call_llm(prompt)
            result = result.strip()
            if result.startswith("```"):
                result = result.split("\n", 1)[-1]
                result = result.rsplit("```", 1)[0]
            result = result.strip()
            schemes = json.loads(result)
            if isinstance(schemes, list):
                return schemes
        except Exception as exc:
            logger.warning("Scheme extraction failed: %s", exc)

        return []
