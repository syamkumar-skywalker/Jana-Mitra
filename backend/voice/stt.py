"""
Jana Mitra — Speech-to-Text (Sarvam AI)
==========================================
Integrates with Sarvam AI's Saaras v3 STT API to convert
Malayalam voice input into text.

Timeout: 30 seconds (rule #6). If timeout occurs, the caller
should prompt the user to type instead.

Exports:
    transcribe_audio(audio_bytes)         — transcribe raw audio bytes
    transcribe_base64(audio_base64)       — transcribe base64-encoded audio
"""

import base64
import logging
from typing import Any, Dict, Optional

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)


async def transcribe_audio(
    audio_bytes: bytes,
    language: str = "ml-IN",
    filename: str = "audio.wav",
) -> Dict[str, Any]:
    """
    Send raw audio bytes to Sarvam AI STT and get the transcript.

    Args:
        audio_bytes: raw audio data (WAV, MP3, WebM, or OGG)
        language: BCP-47 language code (default: ml-IN for Malayalam)
        filename: filename hint for the multipart upload

    Returns:
        dict with:
            - transcript: transcribed text (Malayalam)
            - confidence: transcription confidence (0–1)
            - language_detected: detected language code
            - success: whether transcription succeeded
            - error: error message if failed
    """
    if not settings.SARVAM_API_KEY:
        logger.error("SARVAM_API_KEY not configured")
        return {
            "transcript": "",
            "confidence": 0.0,
            "language_detected": "",
            "success": False,
            "error": "Sarvam API key not configured",
        }

    try:
        logger.info("Sending %d bytes to Sarvam STT (lang=%s)", len(audio_bytes), language)

        # Determine content type from filename
        content_type = "audio/wav"
        if filename.endswith(".mp3"):
            content_type = "audio/mpeg"
        elif filename.endswith(".webm"):
            content_type = "audio/webm"
        elif filename.endswith(".ogg"):
            content_type = "audio/ogg"

        async with httpx.AsyncClient(timeout=settings.SARVAM_TIMEOUT) as client:
            response = await client.post(
                settings.SARVAM_STT_URL,
                headers={
                    "api-subscription-key": settings.SARVAM_API_KEY,
                },
                files={
                    "file": (filename, audio_bytes, content_type),
                },
                data={
                    "language_code": language,
                    "model": "saaras:v2",
                    "with_timestamps": "false",
                },
            )
            response.raise_for_status()

        result = response.json()

        # Sarvam STT response format
        transcript = result.get("transcript", "")
        # Language code from response
        lang_detected = result.get("language_code", language)

        logger.info(
            "STT result: '%s' (lang=%s)",
            transcript[:80] if transcript else "(empty)",
            lang_detected,
        )

        return {
            "transcript": transcript,
            "confidence": 0.9 if transcript else 0.0,  # Sarvam doesn't always return confidence
            "language_detected": lang_detected,
            "success": bool(transcript),
            "error": None if transcript else "Empty transcript returned",
        }

    except httpx.TimeoutException:
        logger.warning("Sarvam STT timed out after %ds", settings.SARVAM_TIMEOUT)
        return {
            "transcript": "",
            "confidence": 0.0,
            "language_detected": "",
            "success": False,
            "error": f"STT timeout after {settings.SARVAM_TIMEOUT}s — please type your message instead",
        }
    except httpx.HTTPStatusError as exc:
        logger.error("Sarvam STT HTTP error %d: %s", exc.response.status_code, exc.response.text)
        return {
            "transcript": "",
            "confidence": 0.0,
            "language_detected": "",
            "success": False,
            "error": f"STT API error: HTTP {exc.response.status_code}",
        }
    except Exception as exc:
        logger.error("Sarvam STT failed: %s", exc)
        return {
            "transcript": "",
            "confidence": 0.0,
            "language_detected": "",
            "success": False,
            "error": f"STT error: {exc}",
        }


async def transcribe_base64(
    audio_base64: str,
    language: str = "ml-IN",
    filename: str = "audio.wav",
) -> Dict[str, Any]:
    """
    Convenience wrapper: decode base64 audio and transcribe it.
    Used when the frontend sends audio as a base64 string.

    Args:
        audio_base64: base64-encoded audio data
        language: BCP-47 language code
        filename: filename hint

    Returns:
        same format as transcribe_audio()
    """
    try:
        audio_bytes = base64.b64decode(audio_base64)
        logger.debug("Decoded %d bytes from base64 audio", len(audio_bytes))
    except Exception as exc:
        logger.error("Failed to decode base64 audio: %s", exc)
        return {
            "transcript": "",
            "confidence": 0.0,
            "language_detected": "",
            "success": False,
            "error": f"Invalid base64 audio: {exc}",
        }

    return await transcribe_audio(audio_bytes, language=language, filename=filename)
