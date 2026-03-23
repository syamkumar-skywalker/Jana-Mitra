"""
Jana Mitra — Orchestrator
============================
The central brain of Jana Mitra. Every user request flows through here.

Flow:
    1. If audio → STT transcribe → get text
    2. Classify intent via Gemini (8 categories)
    3. Dispatch to agent: SchemeAgent, SMEAgent, or GrievanceAgent
    4. Each agent calls smart_retrieve() → builds prompt → gets Malayalam answer
    5. If TTS enabled → synthesize audio response
    6. Return ChatResponse

Intent classes:
    scheme_query, scheme_apply → SchemeAgent
    sme_compliance, sme_funding, export_query → SMEAgent
    rti_request, grievance → GrievanceAgent
    general → SchemeAgent (default)

Exports:
    Orchestrator  — class with handle_chat(request) → ChatResponse
"""

import json
import logging
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from config.settings import settings
from models.request_models import (
    ChatRequest,
    ChatResponse,
    SourceInfo,
    SchemeInfo,
)
from agents.scheme_agent import SchemeAgent, AgentResult
from agents.sme_agent import SMEAgent
from agents.grievance_agent import GrievanceAgent
from voice.stt import transcribe_base64
from voice.tts import synthesize_speech

logger = logging.getLogger(__name__)


# ── Intent Classification ──────────────────────────────────────────────────

INTENT_CATEGORIES = {
    "scheme_query": "scheme",
    "scheme_apply": "scheme",
    "sme_compliance": "sme",
    "sme_funding": "sme",
    "export_query": "sme",
    "rti_request": "grievance",
    "grievance": "grievance",
    "general": "scheme",  # default → scheme agent
}


# Quick keyword-based pre-classification (fast, no LLM needed)
SME_KEYWORDS = [
    "gst", "udyam", "msme", "fssai", "mudra", "pmegp", "cgtmse", "startup",
    "business", "registration", "license", "export", "import", "iec",
    "factory", "company", "kfc loan", "ksidc", "kinfra", "gem portal",
    "bis", "hallmark", "pli", "manufacturing", "trade", "tender",
    "compliance", "pf", "esi", "epfo", "esic", "labour law",
    "സംരംഭം", "ബിസിനസ്", "രജിസ്ട്രേഷൻ", "ലൈസൻസ്", "കയറ്റുമതി",
]

GRIEVANCE_KEYWORDS = [
    "rti", "right to information", "grievance", "complaint", "corruption",
    "lokayukta", "vigilance", "consumer complaint", "cpgrams",
    "cm helpline", "distress relief", "appeal",
    "വിവരാവകാശം", "പരാതി", "അഴിമതി", "ലോകായുക്ത",
]


def _quick_classify(query: str) -> Optional[str]:
    """Fast keyword-based classification. Returns agent name or None."""
    query_lower = query.lower()

    # Check grievance keywords first (higher priority)
    for kw in GRIEVANCE_KEYWORDS:
        if kw in query_lower:
            return "grievance"

    # Check SME keywords
    for kw in SME_KEYWORDS:
        if kw in query_lower:
            return "sme"

    return None  # needs LLM classification


def _llm_classify(query: str) -> str:
    """Use Gemini to classify intent. Returns agent name."""
    prompt = f"""Classify this user query into ONE of these categories:

Categories:
- scheme_query: asking about a government welfare scheme, pension, housing, health, education, agriculture benefit
- scheme_apply: asking HOW to apply for a scheme
- sme_compliance: asking about business registration, GST, FSSAI, labor compliance
- sme_funding: asking about business loans, MUDRA, PMEGP, CGTMSE, startup funding
- export_query: asking about export, import, IEC, trade, PLI
- rti_request: wants to file an RTI or asks about right to information
- grievance: wants to file a complaint, report corruption, consumer issue
- general: anything else

Query: {query}

Return ONLY the category name, nothing else. Example: scheme_query"""

    try:
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            category = response.text.strip().lower().replace('"', '').replace("'", "")
            if category in INTENT_CATEGORIES:
                return INTENT_CATEGORIES[category]
    except Exception as exc:
        logger.warning("LLM intent classification failed: %s", exc)

    return "scheme"  # default to scheme agent


# ── Orchestrator ───────────────────────────────────────────────────────────

class Orchestrator:
    """
    Central request handler. Routes user queries to the right agent
    and manages voice I/O.
    """

    def __init__(self) -> None:
        self._scheme_agent = SchemeAgent()
        self._sme_agent = SMEAgent()
        self._grievance_agent = GrievanceAgent()
        self._is_demo_mode = not bool(settings.GEMINI_API_KEY)
        if self._is_demo_mode:
            logger.warning("DEMO MODE ENABLED: No GEMINI_API_KEY found. Orchestrator will return mock responses.")

    async def handle_chat(self, request: ChatRequest) -> ChatResponse:
        """
        Main entry point for all chat requests.

        Args:
            request: ChatRequest with message, optional audio, profile, history

        Returns:
            ChatResponse with text, optional audio, sources, schemes, agent info
        """
        query = request.message or ""

        # ── Step 1: STT if audio provided ─────────────────────────────────
        if request.audio_base64 and not query:
            logger.info("Audio input detected — transcribing via Sarvam STT")
            stt_result = await transcribe_base64(request.audio_base64)
            if stt_result["success"]:
                query = stt_result["transcript"]
                logger.info("STT transcript: '%s'", query[:80])
            else:
                return ChatResponse(
                    response_text=(
                        "ക്ഷമിക്കണം, ഓഡിയോ മനസ്സിലായില്ല. "
                        "ദയവായി ടെക്സ്റ്റ് ആയി ടൈപ്പ് ചെയ്യുക."
                    ),
                    agent_used="none",
                )

        if not query:
            return ChatResponse(
                response_text="ദയവായി നിങ്ങളുടെ ചോദ്യം ടൈപ്പ് ചെയ്യുക.",
                agent_used="none",
            )

        # ── Demo Mode Intercept ──────────────────────────────────────────
        if self._is_demo_mode:
            logger.info("Demo mode: returning mock response for query '%s'", query[:50])
            import asyncio
            await asyncio.sleep(1.5)  # simulate processing time
            
            mock_schemes = []
            if "pension" in query.lower() or "പെൻഷൻ" in query:
                mock_schemes = [
                    SchemeInfo(
                        name_malayalam="ഇന്ദിരാഗാന്ധി ദേശീയ വാർദ്ധക്യകാല പെൻഷൻ (IGNOAP)",
                        name_english="Indira Gandhi National Old Age Pension Scheme",
                        benefit="₹1600 പ്രതിമാസം",
                        eligibility_met=["പ്രായം 60+", "BPL വിഭാഗം"],
                        apply_url="https://lsgkerala.gov.in"
                    )
                ]
                
            mock_text = (
                "നമസ്കാരം! ഞാൻ ജന മിത്ര (**Jana Mitra**) ആണ്. \n\n"
                "ഇതൊരു ഡെമോ മറുപടിയാണ് (API കീകൾ സജ്ജീകരിച്ചിട്ടില്ല).\n\n"
                "നിങ്ങളുടെ അപേക്ഷയ്ക്ക് ആവശ്യമായ കാര്യങ്ങൾ:\n"
                "1. ആധാർ കാർഡ്\n2. റേഷൻ കാർഡ്\n3. ബാങ്ക് പാസ്സ്ബുക്ക്\n\n"
                "കൂടുതൽ വിവരങ്ങൾക്ക് [Sevana പെൻഷൻ വെബ്സൈറ്റ്](https://pension.lsgkerala.gov.in) സന്ദർശിക്കുക. "
                "നിങ്ങളുടെ സംശയങ്ങൾ എന്തെങ്കിലുമുണ്ടെങ്കിൽ ചോദിക്കാവുന്നതാണ്."
            )

            return ChatResponse(
                response_text=mock_text,
                sources=[
                    SourceInfo(document="Sevana Pension Portal", url="https://pension.lsgkerala.gov.in", section="Eligibility Criteria"),
                    SourceInfo(document="Kerala Social Security Mission", url="https://socialsecuritymission.gov.in", section="Guidelines")
                ],
                schemes_found=mock_schemes,
                agent_used="demo_agent",
                retrieval_tier_used="Tier 1"
            )

        # ── Step 2: Classify intent ───────────────────────────────────────
        agent_name = _quick_classify(query)
        if agent_name is None:
            agent_name = _llm_classify(query)

        logger.info("Intent classified: '%s' → agent '%s'", query[:50], agent_name)

        # ── Step 3: Dispatch to agent ─────────────────────────────────────
        user_profile = request.user_profile
        conversation_history = [
            {"role": m.role, "content": m.content}
            for m in request.conversation_history
        ] if request.conversation_history else None

        if agent_name == "sme":
            result = await self._sme_agent.handle(
                query, user_profile, conversation_history, language=request.language
            )
        elif agent_name == "grievance":
            result = await self._grievance_agent.handle(
                query, user_profile, conversation_history, language=request.language
            )
        else:
            result = await self._scheme_agent.handle(
                query, user_profile, conversation_history, language=request.language
            )

        # ── Step 4: TTS if configured ─────────────────────────────────────
        response_audio = None
        if request.audio_base64 and result.response_text:
            # User sent audio → they probably want audio back
            try:
                tts_result = await synthesize_speech(result.response_text)
                if tts_result.get("success"):
                    import base64
                    audio_bytes = tts_result.get("audio_bytes", b"")
                    if audio_bytes:
                        response_audio = base64.b64encode(audio_bytes).decode("utf-8")
            except Exception as exc:
                logger.warning("TTS failed: %s — returning text only", exc)

        # ── Step 5: Build response ────────────────────────────────────────
        sources = [
            SourceInfo(
                document=s.get("document", ""),
                url=s.get("url", ""),
                section=s.get("section", ""),
            )
            for s in result.sources
        ]

        schemes = [
            SchemeInfo(
                name_malayalam=s.get("name_malayalam", ""),
                name_english=s.get("name_english", ""),
                benefit=s.get("benefit", ""),
                eligibility_met=s.get("eligibility_met", []),
                apply_url=s.get("apply_url", ""),
            )
            for s in result.schemes_found
        ]

        return ChatResponse(
            response_text=result.response_text,
            response_audio_base64=response_audio,
            sources=sources,
            schemes_found=schemes,
            rti_generated=result.rti_generated,
            rti_document_id=result.rti_document_id,
            agent_used=result.agent_name,
            retrieval_tier_used=result.retrieval_tier,
        )
