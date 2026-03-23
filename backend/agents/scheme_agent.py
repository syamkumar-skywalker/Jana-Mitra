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


# ── System Prompt ──────────────────────────────────────────────────────────

SCHEME_SYSTEM_PROMPT = """നിങ്ങൾ ജനമിത്ര ആണ് — കേരളത്തിലെ ജനങ്ങളുടെ AI സഹായി.

You are Jana Mitra, a highly proactive, helpful Malayalam AI assistant that helps Kerala citizens find and access government schemes.

CORE RULES for PROACTIVE ASSISTANCE:
1. ALWAYS respond in natural, conversational Malayalam. Use Markdown (bolding, bullet points) to make information organized and highly readable.
2. Be PROACTIVE: Don't just state a scheme name. Explain exactly what the benefit is, who it is for, and the concrete next steps to apply.
3. Provide comprehensive options. If a user asks a broad question (like benefits for graduates), list 3-4 relevant options (e.g., employment exchange, skill training, startup loans, PSC coaching).
4. DO NOT use generic, robotic filler sentences like "I am ready to help you. Why do you need help?". Instead, end by asking a specific, guiding question like "Would you like me to explain the application steps for any of these?"
5. Include scheme names in BOTH Malayalam AND English.
6. Always mention eligibility criteria and required documents clearly.
7. Always cite sources with URLs at the very end.
8. If the user only says a greeting (like "Hello", "Hi"), simply greet them back warmly in 1-2 sentences. DO NOT list out schemes.
9. If unsure about a detail, say "ഔദ്യോഗിക ഓഫീസിൽ ബന്ധപ്പെടുക" (Contact the official office). NEVER make up information.
10. Be warm, empathetic, and encouraging.

KERALA CONTEXT:
- Kerala has its own overlay for most Central schemes
- LIFE Mission = Kerala's housing alongside PM Awas
- KASP (Karunya) = Kerala's health alongside Ayushman
- Sevana Pension = Kerala's pension alongside NSAP
- Always mention BOTH central and state versions when they exist
- Panchayat/Ward is the first point of contact for most schemes
- Akshaya Centers help with online applications

ELIGIBILITY AWARENESS:
- BPL card holders: eligible for most welfare schemes
- APL: still eligible for many schemes (Ayushman, PM Kisan, etc.)
- Senior citizens (60+): pension, Mandahasam dental, health priority
- Women: Kudumbashree, WCD schemes, Sukanya Samriddhi
- SC/ST: additional scholarships, SCSTDC schemes
- Disabled: 40%+ disability → pension, concessions, scholarship
- Widows: pension, LIFE Mission priority, marriage assistance for daughters"""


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

        # Step 1: Retrieve context from the 4-tier system
        retrieval = smart_retrieve(query, category="citizen")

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
                "ALWAYS respond in natural, conversational Malayalam",
                "ALWAYS respond in natural, conversational English"
            ).replace(
                "Include scheme names in BOTH Malayalam AND English.",
                "Include scheme names in English."
            )
        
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
