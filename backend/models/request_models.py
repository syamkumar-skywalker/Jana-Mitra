"""
Jana Mitra — Request/Response Models
=======================================
Pydantic models for all FastAPI endpoints, matching the API specification exactly.

Exports:
    ChatRequest, ChatResponse
    VoiceTranscribeResponse, VoiceSynthesizeRequest
    IngestRequest, IngestResponse, HealthResponse
    SchemeInfo, SourceInfo
    RTIDocumentResponse, ProfileResponse
    ConversationMessage
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from models.user_profile import UserProfile


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SHARED / NESTED MODELS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ConversationMessage(BaseModel):
    """Single message in conversation history."""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content text")


class SourceInfo(BaseModel):
    """Source citation for a response."""
    document: str = Field(default="", description="Source document or key name")
    url: str = Field(default="", description="Source URL")
    section: str = Field(default="", description="Relevant section or description")


class SchemeInfo(BaseModel):
    """Information about a government scheme found for the user."""
    name_malayalam: str = Field(default="", description="Scheme name in Malayalam")
    name_english: str = Field(default="", description="Scheme name in English")
    benefit: str = Field(default="", description="What benefit the user receives")
    eligibility_met: List[str] = Field(
        default_factory=list,
        description="List of eligibility criteria the user meets",
    )
    apply_url: str = Field(default="", description="URL to apply for the scheme")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/chat
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ChatRequest(BaseModel):
    """Request body for POST /api/chat endpoint."""
    message: str = Field(default="", description="Malayalam text query")
    audio_base64: Optional[str] = Field(
        default=None, description="Base64-encoded audio for voice input (optional)",
    )
    user_profile: Optional[UserProfile] = Field(
        default=None, description="User's demographic profile",
    )
    conversation_history: List[ConversationMessage] = Field(
        default_factory=list, description="Previous messages",
    )
    language: Optional[str] = Field(
        default="ml", description="Preferred response language ('ml' or 'en')",
    )


class ChatResponse(BaseModel):
    """Response body for POST /api/chat endpoint."""
    response_text: str = Field(..., description="Agent response in Malayalam")
    response_audio_base64: Optional[str] = Field(
        default=None, description="Base64-encoded TTS audio of the response",
    )
    sources: List[SourceInfo] = Field(default_factory=list, description="Source citations")
    schemes_found: List[SchemeInfo] = Field(
        default_factory=list, description="Government schemes found",
    )
    rti_generated: bool = Field(default=False, description="Whether RTI was generated")
    rti_document_id: Optional[str] = Field(
        default=None, description="ID of the generated RTI document",
    )
    agent_used: str = Field(default="", description="Which agent: scheme, sme, grievance")
    retrieval_tier_used: str = Field(
        default="", description="Which retrieval tier: local, registry, web",
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/voice/transcribe
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class VoiceTranscribeResponse(BaseModel):
    """Response body for POST /api/voice/transcribe."""
    transcript: str = Field(..., description="Transcribed Malayalam text")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    language_detected: str = Field(default="ml-IN")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/voice/synthesize
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class VoiceSynthesizeRequest(BaseModel):
    """Request body for POST /api/voice/synthesize."""
    text: str = Field(..., description="Malayalam text to convert to speech")
    voice: str = Field(default="default", description="Voice preset")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/profile
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ProfileResponse(BaseModel):
    """Response body for POST /api/profile."""
    profile_id: str = Field(default="", description="Unique profile identifier")
    saved: bool = Field(default=True, description="Whether profile was saved")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GET /api/rti/{document_id}
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class RTIDocumentData(BaseModel):
    """The actual RTI document data nested inside the response."""
    applicant_name: str = Field(default="")
    panchayat: str = Field(default="")
    scheme_name: str = Field(default="")
    information_requested: List[str] = Field(default_factory=list)
    legal_basis: str = Field(default="")
    submission_address: str = Field(default="")
    generated_text: str = Field(default="", description="Full RTI letter in Malayalam")


class RTIDocumentResponse(BaseModel):
    """Response body for GET /api/rti/{document_id}."""
    rti_document: RTIDocumentData


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# POST /api/ingest/trigger
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class IngestRequest(BaseModel):
    """Request body for POST /api/ingest/trigger."""
    source_keys: List[str] = Field(
        default_factory=lambda: ["all"],
        description="Source keys to ingest, or ['all'] for everything",
    )


class IngestResponse(BaseModel):
    """Response body for POST /api/ingest/trigger."""
    status: str = Field(default="started")
    sources_queued: int = Field(default=0)
    estimated_minutes: int = Field(default=0)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GET /api/health
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class HealthResponse(BaseModel):
    """Response body for GET /api/health."""
    status: str = Field(default="healthy")
    qdrant_docs: int = Field(default=0, description="Number of docs in Qdrant")
    gemini: bool = Field(default=False, description="Gemini API reachable")
    sarvam: bool = Field(default=False, description="Sarvam API reachable")
    groq: bool = Field(default=False, description="Groq API reachable")
