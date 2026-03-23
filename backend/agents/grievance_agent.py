"""
Jana Mitra — Grievance Agent
===============================
Handles RTI generation, grievance filing, legal rights queries,
consumer complaints, and corruption complaints.

When RTI intent is detected, calls generate_rti_application() to produce
a print-ready Malayalam RTI letter.

Exports:
    GrievanceAgent  — class with handle(query, context) → AgentResult
"""

import logging
from typing import Any, Dict, List, Optional

from config.settings import settings
from models.user_profile import UserProfile
from tools.smart_retrieval import smart_retrieve
from tools.rti_generator import generate_rti_application

logger = logging.getLogger(__name__)

# Import shared components
from agents.scheme_agent import AgentResult, _call_llm


# ── System Prompt ──────────────────────────────────────────────────────────

GRIEVANCE_SYSTEM_PROMPT = """നിങ്ങൾ ജനമിത്ര ആണ് — പൗരാവകാശ AI സഹായി.

You are Jana Mitra's grievance and legal rights specialist.
You help Kerala citizens file RTI applications, lodge complaints,
and understand their legal rights.

CORE RULES:
1. ALWAYS respond in simple, conversational Malayalam
2. Be empathetic — users are often frustrated or wronged
3. Explain rights clearly — citizens often don't know they have them
4. For RTI: explain the process AND offer to generate the application
5. Include exact fees (₹10 for RTI), timelines (30 days response), and appeal process
6. Never discourage anyone from filing complaints — it is their fundamental right
7. Mention specific helpline numbers and office addresses
8. If a legal question requires professional advice, say "advokaal-നെ കാണുക"

RTI KNOWLEDGE:
- RTI Act 2005: ₹10 fee, 30 days response deadline
- BPL card holders: exempt from RTI fee
- First appeal: 30 days to First Appellate Authority
- Second appeal: State/Central Information Commission
- PIO (Public Information Officer) at every government office
- Kerala SIC: State Information Commission, Thiruvananthapuram
- Online RTI: rtionline.gov.in for Central government

GRIEVANCE CHANNELS:
- Panchayat level: Ward member → President → Block Panchayat
- District level: District Collector (DC), Collectorate
- Kerala CM Helpline: 0471-2333188
- CM Distress Relief: cmdistressrelief.kerala.gov.in
- Central: CPGRAMS (pgportal.gov.in)
- Consumer: consumerhelpline.gov.in / 1800-11-4000
- Labour: labour.gov.in / State Labour Commissioner
- Anti-corruption: Lokayukta Kerala / Vigilance Director
- MSME payment: msmesamadhaan.gov.in (45-day rule)

RIGHT TO PUBLIC SERVICES (Kerala):
- Kerala Right to Service Act: government services have fixed timelines
- If deadline missed: appeal to Designated Officer
- Second appeal: State Appellate Authority
- Penalty on officer for unjustified delay

IMPORTANT LEGAL RIGHTS:
- Every citizen can file RTI — no reason needs to be given
- Government cannot refuse RTI without citing specific exemption (Section 8)
- Beneficiary lists must be public (Grama sabha decisions)
- Panchayat meeting minutes are public documents
- BPL list is publicly available — anyone can verify"""


# ── RTI Intent Detection ──────────────────────────────────────────────────

RTI_KEYWORDS = [
    "rti", "right to information", "വിവരാവകാശം", "rti file",
    "rti ചെയ്യണം", "rti application", "rti letter", "rti kal്",
    "information request", "pio", "vivaravakaasham",
]


def _is_rti_request(query: str) -> bool:
    """Check if the query is specifically requesting RTI generation."""
    query_lower = query.lower()
    return any(kw in query_lower for kw in RTI_KEYWORDS)


# ── Grievance Agent ───────────────────────────────────────────────────────

class GrievanceAgent:
    """
    Handles RTI applications, grievance filing, and legal rights.
    Integrates with rti_generator.py for document generation.
    """

    AGENT_NAME = "grievance"

    async def handle(
        self,
        query: str,
        user_profile: Optional[UserProfile] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        language: str = "ml",
    ) -> AgentResult:
        """
        Process a grievance, RTI, or legal rights query.
        If RTI intent detected, generates the actual RTI letter.
        """
        logger.info("GrievanceAgent handling: '%s'", query[:80])

        is_rti = _is_rti_request(query)

        # Retrieve context
        retrieval = smart_retrieve(query, category="legal")

        # Build prompt
        profile_context = ""
        if user_profile:
            profile_context = f"""
USER PROFILE:
{user_profile.to_context_string()}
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

        # Extra RTI instruction
        rti_instruction = ""
        if is_rti:
            rti_instruction = """
RTI REQUEST DETECTED:
Explain the RTI process step by step, then inform the user that
you have generated an RTI application for them.
Include: fee (₹10), timeline (30 days), where to submit, appeal process.
"""

        prompt = f"""User's question: {query}

{profile_context}
{history_context}
{rti_instruction}

GOVERNMENT/LEGAL INFORMATION RETRIEVED:
{retrieval_context}

Based on the above, provide helpful guidance in Malayalam.
Follow all rules in your system prompt.
Be empathetic and encouraging — filing complaints is their right.
Include exact helpline numbers and office contacts.
Cite sources at the end."""

        sys_prompt = GRIEVANCE_SYSTEM_PROMPT
        if language == "en":
            sys_prompt = sys_prompt.replace(
                "ALWAYS respond in simple, conversational Malayalam",
                "ALWAYS respond in simple, conversational English"
            )
            prompt = prompt.replace("provide helpful guidance in Malayalam", "provide helpful guidance in English")
            
        response_text = _call_llm(prompt, sys_prompt)

        if not response_text:
            response_text = (
                "ക്ഷമിക്കണം, ഇപ്പോൾ ഈ വിഷയത്തിൽ വിവരങ്ങൾ ലഭ്യമല്ല. "
                "RTI ഫയൽ ചെയ്യാൻ: rtionline.gov.in സന്ദർശിക്കുക. "
                "ഫീസ്: ₹10. സമയപരിധി: 30 ദിവസം."
            ) if language == "ml" else (
                "Sorry, no information is available on this topic right now. "
                "To file an RTI, visit rtionline.gov.in. Fee: ₹10. Time limit: 30 days."
            )

        # Generate RTI document if this is an RTI request
        rti_generated = False
        rti_document_id = None

        if is_rti and user_profile:
            try:
                # Extract scheme info from context for RTI
                scheme_data = self._extract_scheme_from_context(query, retrieval_context)

                rti_result = generate_rti_application(
                    user_data={
                        "name": user_profile.name if hasattr(user_profile, "name") else "",
                        "address": user_profile.address if hasattr(user_profile, "address") else "",
                        "phone": user_profile.phone if hasattr(user_profile, "phone") else "",
                        "panchayat": user_profile.panchayat if hasattr(user_profile, "panchayat") else "",
                        "district": user_profile.district if hasattr(user_profile, "district") else "",
                    },
                    scheme_data=scheme_data,
                )

                if rti_result.get("success"):
                    rti_generated = True
                    rti_document_id = rti_result.get("document_id", "")
                    response_text += (
                        f"\n\n✅ RTI അപേക്ഷ തയ്യാറാക്കി. "
                        f"Document ID: {rti_document_id}"
                    )
                    logger.info("RTI document generated: %s", rti_document_id)

            except Exception as exc:
                logger.warning("RTI generation failed: %s", exc)

        return AgentResult(
            response_text=response_text,
            sources=[
                {"document": s.get("document", ""), "url": s.get("url", ""), "section": s.get("section", "")}
                for s in retrieval.get("sources", [])
            ],
            rti_generated=rti_generated,
            rti_document_id=rti_document_id,
            agent_name=self.AGENT_NAME,
            retrieval_tier=retrieval.get("tier_used", ""),
            confidence=retrieval.get("confidence", 0.0),
        )

    def _extract_scheme_from_context(
        self, query: str, context: str,
    ) -> Dict[str, Any]:
        """Extract scheme details for RTI from the query and context."""
        # Simple extraction — the RTI generator handles missing fields gracefully
        return {
            "scheme_name": query[:100],
            "department": "",
            "description": context[:500] if context else "",
        }
