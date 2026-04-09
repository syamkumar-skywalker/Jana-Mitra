"""
Jana Mitra — Orchestrator
============================
The central brain of Jana Mitra. Every user request flows through here.

Flow:
    1. If audio → STT transcribe → get text
    2. Classify intent via Gemini (8 categories)
    3. DECISION ENGINE: Classify query as REALTIME/GENERAL/UNCERTAIN
    4. Dispatch to agent with DecisionVerdict (forces tool-first behavior)
    5. Each agent calls smart_retrieve() → builds prompt → gets Malayalam answer
    6. OUTPUT ENFORCER: Validate response quality before returning
    7. If TTS enabled → synthesize audio response
    8. Return ChatResponse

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
from agents.navigation_agent import NavigationAgent
from agents.prompt_intelligence.intent_distiller import IntentDistiller
from agents.decision_engine import DecisionEngine, QueryCategory
from agents.output_enforcer import OutputEnforcer
from memory.memory_manager import MemoryManager
from voice.stt import transcribe_base64
from voice.tts import synthesize_speech

logger = logging.getLogger(__name__)


# ── Intent Classification ──────────────────────────────────────────────────

INTENT_CATEGORIES = {
    "scheme_discovery": "scheme",
    "application_status": "scheme",
    "document_help": "scheme",
    "sme_guidance": "sme",
    "grievance_filing": "grievance",
    "navigation": "navigation",
}


# ── Orchestrator ───────────────────────────────────────────────────────────

class Orchestrator:
    """
    Central request handler. Routes user queries through the Intent Distiller
    before dispatching highly optimized context to the specialist agents.
    """

    def __init__(self) -> None:
        self._scheme_agent = SchemeAgent()
        self._sme_agent = SMEAgent()
        self._grievance_agent = GrievanceAgent()
        self._navigation_agent = NavigationAgent()
        
        # Initialize Cognitive Memory & Distiller Layers
        self._reasoner = IntentDistiller()
        self._memory_manager = MemoryManager()
        
        # Initialize Decision Engine & Output Enforcer
        self._decision_engine = DecisionEngine()
        self._output_enforcer = OutputEnforcer()
        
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

        # ── Step 2: Intent Distiller (replaces CRE) ──────────────────────
        session_id = request.user_profile.phone if getattr(request.user_profile, 'phone', None) else "default"
        history_dicts = [
            {"role": m.role, "content": m.content}
            for m in request.conversation_history
        ] if request.conversation_history else None

        # Build highly-dense context payload via the Memory Manager (STM + LTM + Episodic hits)
        context_payload = self._memory_manager.build_context(
            session_id=session_id,
            user_id=session_id,  # Pseudonymizing session_id to user_id for strict boundaries
            current_query=query,
            history=history_dicts,
            user_profile=request.user_profile
        )
        
        # Pass everything into the Intent Distiller single-pass LLM extraction
        distiller_output = self._reasoner.analyze(query, context_payload)
        
        if not distiller_output:
            logger.error("Intent Distiller failed completely. Falling back to naive routing.")
            from pydantic import BaseModel
            class DefaultDistiller(BaseModel):
                primary_intent: str = "scheme_discovery"
                knowledge_probe_query: str = query
            distiller_output = DefaultDistiller()

        raw_intent = getattr(distiller_output, 'primary_intent', 'scheme_discovery')
        agent_name = INTENT_CATEGORIES.get(raw_intent, 'scheme')
        optimized_prompt = getattr(distiller_output, 'knowledge_probe_query', query)

        logger.info("Distiller routing intent '%s' → agent '%s'", raw_intent, agent_name)

        # ── Step 2.5: DECISION ENGINE — classify REALTIME vs GENERAL ──────
        verdict = self._decision_engine.classify(query, intent=raw_intent)
        logger.info(
            "Decision Engine verdict: %s (requires_web=%s, conf=%.2f)",
            verdict.category.value, verdict.requires_web_tools, verdict.confidence,
        )

        # ── Step 3: Dispatch optimized Prompt to targeted downstream Agent ─
        # We pass the full distiller_output AND decision verdict as kwargs
        kwargs = {
            "language": request.language,
            "distiller_payload": distiller_output,
            "decision_verdict": verdict,
        }
        
        if agent_name == "sme":
            result = await self._sme_agent.handle(
                optimized_prompt, request.user_profile, history_dicts, **kwargs
            )
        elif agent_name == "grievance":
            result = await self._grievance_agent.handle(
                optimized_prompt, request.user_profile, history_dicts, **kwargs
            )
        elif agent_name == "navigation":
            result = await self._navigation_agent.handle(
                query, request.user_profile, history_dicts, **kwargs
            )
        else:
            result = await self._scheme_agent.handle(
                optimized_prompt, request.user_profile, history_dicts, **kwargs
            )

        # ── Step 3.5: OUTPUT ENFORCER — validate response quality ─────────
        enforced = self._output_enforcer.enforce(
            response_text=result.response_text,
            was_realtime=(verdict.category in (QueryCategory.REALTIME, QueryCategory.UNCERTAIN)),
            retrieval_context="",  # agents already used retrieval internally
            sources=result.sources,
            language=request.language,
            agent_category=agent_name,
        )
        if enforced.was_modified:
            logger.info(
                "Output Enforcer modified response: %s (quality=%.2f)",
                enforced.modifications_made,
                enforced.quality_report.quality_score if enforced.quality_report else 0,
            )
            result.response_text = enforced.text

        # Dispatch cognitive execution telemetry back across all 3 layers (STM, LTM, Episodic)
        self._memory_manager.update_all_layers(
            session_id=session_id,
            user_id=session_id,
            current_query=query,
            distiller_output=distiller_output,
            response_text=result.response_text,
            agent_used=result.agent_name,
            agent_memory_write=getattr(result, 'memory_write', None)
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
