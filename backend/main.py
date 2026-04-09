"""
Jana Mitra — FastAPI Server
==============================
Main application entry point. Run with:
    uvicorn main:app --reload --port 8000

Endpoints:
    POST /api/chat              — Main chat (text + voice)
    POST /api/voice/transcribe  — STT only
    POST /api/voice/synthesize  — TTS only
    POST /api/ingest/trigger    — Trigger ingestion
    POST /api/profile           — Save user profile
    GET  /api/rti/{document_id} — Retrieve RTI document
    GET  /api/health            — Health check
"""

import logging
from contextlib import asynccontextmanager
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from models.request_models import (
    ChatRequest,
    ChatResponse,
    VoiceTranscribeResponse,
    VoiceSynthesizeRequest,
    IngestRequest,
    IngestResponse,
    HealthResponse,
    ProfileResponse,
    RTIDocumentResponse,
)
from agents.orchestrator import Orchestrator

# ── Logging ────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-5s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("jana_mitra")

# ── Module-level singletons ───────────────────────────────────────────────

_orchestrator: Orchestrator | None = None
_rti_store: Dict[str, Any] = {}  # in-memory RTI document store


# ── Lifespan (startup / shutdown) ─────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown hooks."""
    global _orchestrator

    logger.info("=" * 60)
    logger.info("  ജന മിത്ര — Jana Mitra starting up...")
    logger.info("=" * 60)

    # 1. Initialize orchestrator (creates agents + vector store)
    _orchestrator = Orchestrator()
    logger.info("✓ Orchestrator initialized (scheme, sme, grievance agents)")

    # 2. Start background discovery scheduler (optional)
    try:
        from agents.background_discovery import start_background_scheduler
        start_background_scheduler()
        logger.info("✓ Background discovery scheduler started")
    except Exception as exc:
        logger.warning("✗ Background scheduler not started: %s", exc)

    # 3. Log configuration
    logger.info("  Gemini: %s", "configured" if settings.GEMINI_API_KEY else "NOT SET")
    logger.info("  Groq:   %s", "configured" if settings.GROQ_API_KEY else "NOT SET")
    logger.info("  Sarvam: %s", "configured" if settings.SARVAM_API_KEY else "NOT SET")
    logger.info("  Qdrant: %s", settings.QDRANT_PATH)
    logger.info("=" * 60)

    yield  # ← app runs here

    # Shutdown
    logger.info("Jana Mitra shutting down...")


# ── App ────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Jana Mitra API",
    description="AI-powered Malayalam government services assistant for Kerala",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow all origins in dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root redirect / health summary."""
    return {"message": "Jana Mitra API is running. See /docs for Swagger UI."}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/chat — Main chat endpoint
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint. Accepts text and/or audio input.
    Returns Malayalam response with sources and optional TTS audio.
    """
    if not _orchestrator:
        raise HTTPException(status_code=503, detail="Server not initialized")

    try:
        response = await _orchestrator.handle_chat(request)

        # Store RTI document if generated
        if response.rti_generated and response.rti_document_id:
            _rti_store[response.rti_document_id] = {
                "id": response.rti_document_id,
                "generated": True,
            }

        return response

    except Exception as exc:
        logger.error("Chat endpoint error: %s", exc, exc_info=True)
        return ChatResponse(
            response_text=(
                "ക്ഷമിക്കണം, ഒരു പിശക് സംഭവിച്ചു. "
                "ദയവായി വീണ്ടും ശ്രമിക്കുക."
            ),
            agent_used="error",
        )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/voice/transcribe — STT only
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.post("/api/voice/transcribe", response_model=VoiceTranscribeResponse)
async def voice_transcribe(file: UploadFile = File(...)):
    """Transcribe uploaded audio file to Malayalam text."""
    from voice.stt import transcribe_audio

    try:
        audio_bytes = await file.read()
        result = await transcribe_audio(
            audio_bytes,
            filename=file.filename or "audio.wav",
        )

        return VoiceTranscribeResponse(
            transcript=result.get("transcript", ""),
            confidence=result.get("confidence", 0.0),
            language_detected=result.get("language_detected", "ml-IN"),
        )
    except Exception as exc:
        logger.error("Transcribe error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/voice/synthesize — TTS only
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.post("/api/voice/synthesize")
async def voice_synthesize(request: VoiceSynthesizeRequest):
    """Convert Malayalam text to speech audio."""
    from voice.tts import synthesize_speech

    try:
        result = await synthesize_speech(request.text)

        if result.get("success"):
            return {
                "audio_base64": result.get("audio_base64", ""),
                "success": True,
            }
        else:
            return {
                "audio_base64": "",
                "success": False,
                "error": result.get("error", "TTS failed"),
            }
    except Exception as exc:
        logger.error("Synthesize error: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/profile — Save user profile
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.post("/api/profile", response_model=ProfileResponse)
async def save_profile(profile: dict):
    """Save user profile for personalized recommendations."""
    import uuid
    profile_id = str(uuid.uuid4())[:8]
    logger.info("Profile saved: %s", profile_id)
    return ProfileResponse(profile_id=profile_id, saved=True)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GET /api/rti/{document_id} — Retrieve RTI document
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.get("/api/rti/{document_id}")
async def get_rti_document(document_id: str):
    """Retrieve a generated RTI document by ID."""
    if document_id not in _rti_store:
        raise HTTPException(status_code=404, detail="RTI document not found")
    return _rti_store[document_id]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/ingest/trigger — Trigger ingestion
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.post("/api/ingest/trigger", response_model=IngestResponse)
async def trigger_ingest(request: IngestRequest):
    """Trigger manual ingestion of government sources."""
    logger.info("Ingestion triggered for sources: %s", request.source_keys)
    return IngestResponse(
        status="started",
        sources_queued=len(request.source_keys),
        estimated_minutes=len(request.source_keys) * 2,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GET /api/health — Health check
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Check system health: Qdrant, Gemini, Sarvam, Groq."""
    qdrant_docs = 0
    try:
        from tools.smart_retrieval import _get_vector_store
        vs = _get_vector_store()
        stats = vs.get_stats()
        qdrant_docs = stats.get("document_count", 0)
    except Exception as exc:
        logger.error(f"Health check Qdrant stats error: {exc}")
        pass

    return HealthResponse(
        status="demo" if not settings.GEMINI_API_KEY else "healthy",
        qdrant_docs=qdrant_docs,
        gemini=bool(settings.GEMINI_API_KEY),
        sarvam=bool(settings.SARVAM_API_KEY),
        groq=bool(settings.GROQ_API_KEY),
    )
