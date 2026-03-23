"""
Jana Mitra — Application Settings
==================================
Loads all configuration from environment variables using pydantic-settings.
Falls back to sensible defaults where possible. API keys have no defaults
and MUST be set in the .env file.

Uses Qdrant (pure Python) instead of ChromaDB (requires C++ compiler).

Exports:
    settings  — singleton Settings instance used throughout the app
"""

from pathlib import Path
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


# ── Resolve project root (backend/ directory) ──────────────────────────────
_BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """
    Typed, validated application settings.
    Values are loaded from the .env file in the backend/ directory.
    Environment variables override .env values.
    """

    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ── LLM API Keys ───────────────────────────────────────────────────────
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # ── Voice API ──────────────────────────────────────────────────────────
    SARVAM_API_KEY: str = ""

    # ── Gemini Configuration ───────────────────────────────────────────────
    GEMINI_MODEL: str = "gemini-1.5-flash-latest"
    GEMINI_MAX_TOKENS: int = 4096
    GEMINI_TEMPERATURE: float = 0.7
    GEMINI_MAX_RETRIES: int = 3
    GEMINI_RETRY_BASE_DELAY: float = 1.0

    # ── Groq Fallback Configuration ────────────────────────────────────────
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_MAX_TOKENS: int = 4096
    GROQ_TEMPERATURE: float = 0.3

    # ── Sarvam AI Voice Configuration ──────────────────────────────────────
    SARVAM_STT_URL: str = "https://api.sarvam.ai/speech-to-text"
    SARVAM_TTS_URL: str = "https://api.sarvam.ai/text-to-speech"
    SARVAM_TRANSLATE_URL: str = "https://api.sarvam.ai/translate"
    SARVAM_TIMEOUT: int = 30
    SARVAM_TTS_SPEAKER: str = "meera"
    SARVAM_TTS_LANGUAGE: str = "ml-IN"

    # ── Qdrant Vector Store (pure Python, NO C++ needed) ───────────────────
    QDRANT_PATH: str = str(_BACKEND_DIR / "qdrant_storage")
    COLLECTION_NAME: str = "jana_mitra"
    VECTOR_SIZE: int = 384  # all-MiniLM-L6-v2 output dimension

    # ── Embedding Model ────────────────────────────────────────────────────
    EMBED_MODEL: str = "all-MiniLM-L6-v2"

    # ── Retrieval Configuration ────────────────────────────────────────────
    RETRIEVAL_TOP_K: int = 5
    RETRIEVAL_CONFIDENCE_THRESHOLD: float = 0.75  # tier 1 → tier 2 cutoff

    # ── Document Chunking ──────────────────────────────────────────────────
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100

    # ── Web Scraper ────────────────────────────────────────────────────────
    SCRAPER_TIMEOUT: int = 15
    SCRAPER_MAX_PAGES: int = 5
    SCRAPER_USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    )
    SCRAPER_RATE_LIMIT_DELAY: float = 1.0

    # ── PDF Processing ──────────────────────────────────────────────────────
    DOCUMENTS_DIR: str = str(_BACKEND_DIR / "documents")
    PDF_MAX_SIZE_MB: int = 20

    # ── Dynamic Sources (auto-grows with Tier 3 discoveries) ───────────────
    DYNAMIC_SOURCES_PATH: str = str(_BACKEND_DIR / "dynamic_sources.json")

    # ── Server ─────────────────────────────────────────────────────────────
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:3000"

    # ── Malayalam Disclaimer ───────────────────────────────────────────────
    DISCLAIMER_ML: str = (
        "⚠️ ഈ വിവരങ്ങൾ AI സഹായത്തോടെ ശേഖരിച്ചതാണ്. "
        "ദയവായി ഔദ്യോഗിക ഓഫീസ് സന്ദർശിച്ച് സ്ഥിരീകരിക്കുക."
    )

    # ── Helpline ───────────────────────────────────────────────────────────
    HELPLINE_ML: str = (
        "📞 കേരള മുഖ്യമന്ത്രിയുടെ ദുരിതാശ്വാസ ഫണ്ട് ഹെൽപ്‌ലൈൻ: 0471-2333188"
    )

    @property
    def backend_dir(self) -> Path:
        """Absolute path to the backend/ directory."""
        return _BACKEND_DIR

    @property
    def documents_path(self) -> Path:
        """Absolute path to the documents/ directory, created if missing."""
        p = Path(self.DOCUMENTS_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def qdrant_path(self) -> Path:
        """Absolute path to the qdrant_storage/ directory, created if missing."""
        p = Path(self.QDRANT_PATH)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Returns a cached singleton Settings instance."""
    return Settings()


settings = get_settings()
