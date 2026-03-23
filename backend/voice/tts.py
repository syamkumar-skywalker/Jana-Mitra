"""
Jana Mitra — Text-to-Speech (Sarvam AI)
==========================================
Integrates with Sarvam AI's Bulbul v2 TTS API to convert
Malayalam text responses into spoken audio.

Timeout: 30 seconds (rule #6). If timeout occurs, the response
is returned as text only without audio.

Exports:
    synthesize_speech(text)          — get audio bytes for Malayalam text
    synthesize_to_base64(text)       — get base64-encoded audio string
"""

import base64
import logging
from typing import Any, Dict, Optional

import httpx

from config.settings import settings

logger = logging.getLogger(__name__)


async def synthesize_speech(
    text: str,
    speaker: str | None = None,
    language: str | None = None,
) -> Dict[str, Any]:
    """
    Convert Malayalam text to speech using Sarvam AI Bulbul v2.

    Args:
        text: Malayalam text to speak (max ~2000 chars per call)
        speaker: voice preset (default: settings.SARVAM_TTS_SPEAKER)
        language: language code (default: settings.SARVAM_TTS_LANGUAGE)

    Returns:
        dict with:
            - audio_bytes: raw audio data (MP3 format)
            - content_type: MIME type of the audio
            - success: whether synthesis succeeded
            - error: error message if failed
    """
    if not settings.SARVAM_API_KEY:
        logger.error("SARVAM_API_KEY not configured")
        return {
            "audio_bytes": b"",
            "content_type": "",
            "success": False,
            "error": "Sarvam API key not configured",
        }

    if not text or not text.strip():
        logger.warning("Empty text passed to TTS")
        return {
            "audio_bytes": b"",
            "content_type": "",
            "success": False,
            "error": "Empty text",
        }

    speaker = speaker or settings.SARVAM_TTS_SPEAKER
    language = language or settings.SARVAM_TTS_LANGUAGE

    # Truncate very long texts (Sarvam has per-request limits)
    max_chars = 2000
    if len(text) > max_chars:
        logger.warning("TTS text truncated from %d to %d chars", len(text), max_chars)
        text = text[:max_chars]

    try:
        logger.info("Sending %d chars to Sarvam TTS (speaker=%s)", len(text), speaker)

        async with httpx.AsyncClient(timeout=settings.SARVAM_TIMEOUT) as client:
            response = await client.post(
                settings.SARVAM_TTS_URL,
                headers={
                    "api-subscription-key": settings.SARVAM_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": [text],
                    "target_language_code": language,
                    "speaker": speaker,
                    "model": "bulbul:v1",
                    "pitch": 0,
                    "pace": 1.0,
                    "loudness": 1.5,
                    "enable_preprocessing": True,
                },
            )
            response.raise_for_status()

        result = response.json()

        # Sarvam TTS returns base64-encoded audio in the response
        audios = result.get("audios", [])
        if audios and audios[0]:
            audio_base64_str = audios[0]
            audio_bytes = base64.b64decode(audio_base64_str)

            logger.info("TTS generated %d bytes of audio", len(audio_bytes))

            return {
                "audio_bytes": audio_bytes,
                "content_type": "audio/wav",
                "success": True,
                "error": None,
            }
        else:
            logger.warning("Sarvam TTS returned empty audio")
            return {
                "audio_bytes": b"",
                "content_type": "",
                "success": False,
                "error": "TTS returned empty audio",
            }

    except httpx.TimeoutException:
        logger.warning("Sarvam TTS timed out after %ds", settings.SARVAM_TIMEOUT)
        return {
            "audio_bytes": b"",
            "content_type": "",
            "success": False,
            "error": f"TTS timeout after {settings.SARVAM_TIMEOUT}s",
        }
    except httpx.HTTPStatusError as exc:
        logger.error("Sarvam TTS HTTP error %d: %s", exc.response.status_code, exc.response.text)
        return {
            "audio_bytes": b"",
            "content_type": "",
            "success": False,
            "error": f"TTS API error: HTTP {exc.response.status_code}",
        }
    except Exception as exc:
        logger.error("Sarvam TTS failed: %s", exc)
        return {
            "audio_bytes": b"",
            "content_type": "",
            "success": False,
            "error": f"TTS error: {exc}",
        }


async def synthesize_to_base64(
    text: str,
    speaker: str | None = None,
    language: str | None = None,
) -> Dict[str, Any]:
    """
    Convenience wrapper: convert text to speech and return base64 string.
    Used when the frontend expects audio as a base64 string in the JSON response.

    Args:
        text: Malayalam text to speak
        speaker: voice preset
        language: language code

    Returns:
        dict with:
            - audio_base64: base64-encoded audio string (empty on failure)
            - content_type: MIME type
            - success: whether synthesis succeeded
            - error: error message if failed
    """
    result = await synthesize_speech(text, speaker=speaker, language=language)

    audio_base64 = ""
    if result["success"] and result["audio_bytes"]:
        audio_base64 = base64.b64encode(result["audio_bytes"]).decode("utf-8")

    return {
        "audio_base64": audio_base64,
        "content_type": result.get("content_type", ""),
        "success": result["success"],
        "error": result.get("error"),
    }
