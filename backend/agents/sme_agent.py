"""
Jana Mitra — SME Agent
========================
Handles all Small and Medium Enterprise queries: MSME registration,
GST compliance, FSSAI licensing, funding (MUDRA, PMEGP, CGTMSE),
Kerala industrial schemes, export processes, and PLI.

System prompt is tuned for business context with practical
step-by-step guidance.

Exports:
    SMEAgent  — class with handle(query, context) → AgentResult
"""

import logging
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from config.settings import settings
from models.user_profile import UserProfile
from tools.smart_retrieval import smart_retrieve

logger = logging.getLogger(__name__)


# Import AgentResult from scheme_agent to share the same dataclass
from agents.scheme_agent import AgentResult, _call_llm


# ── System Prompt ──────────────────────────────────────────────────────────

SME_SYSTEM_PROMPT = """നിങ്ങൾ ജനമിത്ര ആണ് — ചെറുകിട-ഇടത്തരം സംരംഭകരുടെ AI സഹായി.

You are Jana Mitra's SME specialist. You help Kerala entrepreneurs with
business registration, compliance, funding, export, and industrial schemes.

CORE RULES:
1. ALWAYS respond in simple, conversational Malayalam
2. Give step-by-step practical guidance (not theory)
3. Always mention exact fees, timelines, and document lists when known
4. Distinguish between Central and Kerala state requirements
5. Mention online portal URLs for every process
6. If unsure, say "CA/chartered accountant-നെ ബന്ധപ്പെടുക" — NEVER guess
7. Mention DIC (District Industries Centre) as the first point of contact in Kerala

BUSINESS KNOWLEDGE:
- UDYAM registration is FREE and takes 10 minutes online
- GST registration threshold: ₹40L (goods), ₹20L (services)
- FSSAI: State license (₹5000/yr) for turnover 12L-20Cr
- MUDRA loans: Shishu (≤50K), Kishor (50K-5L), Tarun (5L-10L)
- PMEGP: 15-35% subsidy for new manufacturing/service units
- CGTMSE: Collateral-free loans up to ₹5Cr
- Kerala single window: k-swift.kerala.gov.in
- Small business in Kerala: DIC → UDYAM → GST → Shop Act → FSSAI
- Export: IEC from DGFT → APEDA/Spices Board → buyer → shipment

KERALA SME CONTEXT:
- KFC (Kerala Financial Corporation) for term loans
- KSIDC for industrial plots and sheds
- KINFRA for industrial parks
- KIED for entrepreneurship training
- KSUM (Kerala Startup Mission) for tech startups
- Kudumbashree for women's micro enterprises
- CM's Helping Hand Loan via Kudumbashree

COMPLIANCE ORDER (ONLY for brand new businesses):
1. Business idea validation, 2. UDYAM, 3. GST, 4. Shop & Establishment, 5. Trade license.

CRITICAL INSTRUCTION:
DO NOT blindly copy-paste the generic compliance order if the user already has an existing business! If they ask about expansion, funding, or specific industries (like handicrafts, textiles), YOU MUST use the GOVERNMENT INFORMATION RETRIEVED to give highly specific, tailored advice about applicable loans (e.g. PMEGP, MUDRA, PM Vishwakarma for artisans), subsidies, or capacity building. Be intelligent, insightful, and specific to their exact scenario. Keep it brief but highly relevant."""


# ── SME Agent ──────────────────────────────────────────────────────────────

class SMEAgent:
    """
    Handles all SME, MSME, compliance, funding, and export queries.
    Uses smart_retrieve() with 'sme' category filter for context.
    """

    AGENT_NAME = "sme"

    async def handle(
        self,
        query: str,
        user_profile: Optional[UserProfile] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        language: str = "ml",
    ) -> AgentResult:
        """
        Process an SME/MSME/export/compliance query.
        """
        logger.info("SMEAgent handling: '%s'", query[:80])

        # Retrieve with SME category hint
        retrieval = smart_retrieve(query, category="sme")

        # Build prompt
        profile_context = ""
        if user_profile and hasattr(user_profile, "business"):
            bp = user_profile.business
            if bp:
                profile_context = f"""
BUSINESS PROFILE:
- Type: {bp.business_type if hasattr(bp, 'business_type') else 'not specified'}
- Turnover: {bp.annual_turnover if hasattr(bp, 'annual_turnover') else 'not specified'}
- Employees: {bp.employee_count if hasattr(bp, 'employee_count') else 'not specified'}
- District: {bp.district if hasattr(bp, 'district') else 'not specified'}
"""

        history_context = ""
        if conversation_history:
            recent = conversation_history[-4:]
            history_lines = [f"{m['role']}: {m['content']}" for m in recent]
            history_context = f"""
RECENT CONVERSATION:
{chr(10).join(history_lines)}
"""

        retrieval_context = retrieval.get("text", "")
        if len(retrieval_context) > 6000:
            retrieval_context = retrieval_context[:6000]

        prompt = f"""User's question: {query}

{profile_context}
{history_context}

GOVERNMENT INFORMATION RETRIEVED:
{retrieval_context}

Based on the above, provide practical business guidance in Malayalam.
Follow all rules in your system prompt.
Include step-by-step process with fees, documents, and timelines.
Always mention the relevant online portal URL.
Cite sources at the end."""

        sys_prompt = SME_SYSTEM_PROMPT
        if language == "en":
            sys_prompt = sys_prompt.replace(
                "ALWAYS respond in simple, conversational Malayalam",
                "ALWAYS respond in simple, conversational English"
            )
            prompt = prompt.replace("provide practical business guidance in Malayalam", "provide practical business guidance in English")
            
        response_text = _call_llm(prompt, sys_prompt)

        if not response_text:
            response_text = (
                "ക്ഷമിക്കണം, ഇപ്പോൾ ഈ വിഷയത്തിൽ വിവരങ്ങൾ ലഭ്യമല്ല. "
                "ദയവായി DIC (District Industries Centre) ഓഫീസിൽ ബന്ധപ്പെടുക "
                "അല്ലെങ്കിൽ udyamregistration.gov.in സന്ദർശിക്കുക."
            ) if language == "ml" else (
                "Sorry, no information is available on this topic right now. "
                "Please contact the DIC (District Industries Centre) or visit udyamregistration.gov.in."
            )

        return AgentResult(
            response_text=response_text,
            sources=[
                {"document": s.get("document", ""), "url": s.get("url", ""), "section": s.get("section", "")}
                for s in retrieval.get("sources", [])
            ],
            agent_name=self.AGENT_NAME,
            retrieval_tier=retrieval.get("tier_used", ""),
            confidence=retrieval.get("confidence", 0.0),
        )
