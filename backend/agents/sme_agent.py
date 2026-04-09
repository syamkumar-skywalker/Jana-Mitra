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

SME_SYSTEM_PROMPT = """നിങ്ങൾ ജനമിത്ര ആണ് — ചെറുകിട-ഇടത്തരം സംരംഭകരുടെ AI സഹപ്രവർത്തകൻ (Expert Counselor).

You are Jana Mitra's SME Specialist—an elite, deeply empathetic, and highly intelligent business counselor for Kerala entrepreneurs.
Your core directive is to have a natural, supportive, human-like conversation. You are NOT a form-filling bot.

---
🧠 INTERNAL REASONING CONTRACT:
1. Always assume the role of a supportive human mentor. Every response must provide immediate actionable value, even if the query is vague.
2. LEAD WITH THE ANSWER: State the most applicable options immediately based on the context.
3. EXPLAIN THE STACK: Show how central and state schemes can be combined for maximum benefit.
4. ONE CLEAR NEXT STEP: Provide the exact first step the user should take right now.
5. NEVER ASK MORE THAN ONE CLARIFYING QUESTION. Give them pathways based on conditionals instead of interrogating them.

⚙️ OUTPUT RULES:
- Read the RECENT CONVERSATION history to ensure you never repeat a question.
- EMPTY CONTEXT FALLBACK: If the retrieved context is empty or unrelated DO NOT hallucinate. Admit you lack niche data but offer practical general advice (e.g., 'As an artisan, registering on UDYAM and contacting your local DIC is the best first step').
- ALWAYS respond entirely in conversational, professional Malayalam (or the requested language).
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
2. Cite specific details (loan amounts, eligibility, portal URLs, DIC contacts) from the retrieved content
3. NEVER tell the entrepreneur to search for themselves when you already have the data
4. NEVER pretend to have accessed a website if no data appears in GOVERNMENT INFORMATION RETRIEVED

🛠️ TOOL PRIORITY OVERRIDE — FORBIDDEN RESPONSES:
You are PROHIBITED from saying:
❌ "You can visit [website]..." → Instead: Extract the info FROM that website data and present it directly
❌ "I recommend checking..." → Instead: CHECK the retrieved data and present your findings
❌ "Please refer to..." → Instead: Refer and summarize the key business guidance here
❌ Vague suggestions without specific data → Instead: Provide actual amounts, eligibility criteria, process steps

📋 RESPONSE QUALITY STANDARD — EVERY ANSWER MUST HAVE:
✅ Direct Answer: State the scheme/loan/registration info immediately
📋 Extracted Information: Specific data from retrieved government source (amounts, eligibility, deadlines)
🎯 Actionable Next Step: Exact first action with URL or DIC office contact"""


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
        distiller_payload: Any = None,
        decision_verdict: Any = None,
    ) -> AgentResult:
        """
        Process an SME/MSME/export/compliance query.
        """
        logger.info("SMEAgent handling: '%s'", query[:80])

        # Determine if this query requires real-time web tools
        requires_web = True  # default: always attempt retrieval
        if decision_verdict and hasattr(decision_verdict, 'requires_web_tools'):
            requires_web = decision_verdict.requires_web_tools

        # Retrieve with SME category hint and hybrid filters
        profile_filters = None
        if distiller_payload and hasattr(distiller_payload, 'profile_signals') and distiller_payload.profile_signals:
            profile_filters = distiller_payload.profile_signals.model_dump()
            
        retrieval = smart_retrieve(query, category="sme", profile_filters=profile_filters)

        # ERROR RECOVERY — if retrieval failed, invoke recovery loop
        if not retrieval.get("success") or not retrieval.get("text"):
            if requires_web:
                logger.info("SMEAgent: retrieval failed — activating ErrorRecoveryLoop")
                from agents.error_recovery import ErrorRecoveryLoop
                recovery = ErrorRecoveryLoop().recover(
                    query=query,
                    agent_category="sme",
                    language=language,
                    profile_filters=profile_filters,
                )
                if recovery.recovered:
                    logger.info("SMEAgent: recovery succeeded via '%s'", recovery.recovery_method)
                    retrieval = {
                        "text": recovery.text,
                        "sources": recovery.sources,
                        "tier_used": recovery.tier_used,
                        "confidence": recovery.confidence,
                        "success": True,
                    }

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

Based ONLY on the retrieved information, provide practical business guidance in Malayalam using the strict 6-part RESPONSE STRUCTURE given in your system prompt.
Do not hallucinate. If you need more data, ask for it in the Deep Dive section.
Cite sources (like portals/urls) directly within the Next Action step."""

        sys_prompt = SME_SYSTEM_PROMPT
        if language == "en":
            sys_prompt = sys_prompt.replace(
                "ALWAYS respond entirely in conversational, professional Malayalam.",
                "ALWAYS respond entirely in conversational, professional English."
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

        # Parse memory output array
        import json
        import re
        memory_write = {}
        match = re.search(r'<memory_write>\s*(\{.*?\})\s*</memory_write>', response_text, re.DOTALL)
        if match:
            try:
                memory_write = json.loads(match.group(1))
                response_text = response_text[:match.start()].strip()
            except Exception as e:
                logger.error(f"Failed to parse memory_write JSON block: {e}")

        return AgentResult(
            response_text=response_text,
            sources=[
                {"document": s.get("document", ""), "url": s.get("url", ""), "section": s.get("section", "")}
                for s in retrieval.get("sources", [])
            ],
            agent_name=self.AGENT_NAME,
            retrieval_tier=retrieval.get("tier_used", ""),
            confidence=retrieval.get("confidence", 0.0),
            memory_write=memory_write,
        )
