"""Music generation service using Google Lyria via Gemini API."""

from __future__ import annotations
import asyncio
import logging
from pathlib import Path
from uuid import uuid4

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from backend.app.config import settings

logger = logging.getLogger(__name__)


def _is_quota_exhausted(e: ClientError) -> bool:
    s = str(e)
    return any(
        marker in s
        for marker in (
            "RESOURCE_EXHAUSTED",
            "Quota exceeded",
            "requests_per_minute",
            "requests per minute",
        )
    )


def _is_not_found_or_no_access(e: ClientError) -> bool:
    s = str(e)
    return any(
        marker in s
        for marker in (
            "NOT_FOUND",
            "does not have access",
            "was not found or your project does not have access",
        )
    )


def _candidate_models(preferred: str) -> list[str]:
    # Order matters: we try “related family” variants first, then older aliases.
    candidates: list[str] = [preferred]

    if preferred in ("lyria-3-pro", "lyria-3-pro-preview"):
        candidates.extend(["lyria-3-clip", "lyria-3-clip-preview"])
    if preferred in ("lyria-3-clip", "lyria-3-clip-preview"):
        candidates.extend(["lyria-3-pro", "lyria-3-pro-preview"])

    candidates.extend(["lyria-002", "lyria-2"])

    seen: set[str] = set()
    out: list[str] = []
    for c in candidates:
        if c not in seen:
            out.append(c)
            seen.add(c)
    return out


async def generate_music(music_prompt: str, lyrics: str, *, language: str = "ru") -> Path:
    """Generate a music track matching the given style and lyrics.

    Returns the path to the saved audio file (mp3).
    """
    if settings.music_provider != "gemini":
        raise RuntimeError(
            "Unsupported music provider. This project allows only Gemini API for music."
        )
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is required for music generation.")

    client = genai.Client(api_key=settings.gemini_api_key)
    logger.info("Requesting Lyria music generation via Gemini API")

    lang_label = "Russian" if (language or "ru").lower().startswith("ru") else "English"
    prompt = (
        f"Generate a song in the following style: {music_prompt}\n\n"
        f"Lyrics (in {lang_label}):\n{lyrics}\n\n"
        "The song should be 30-60 seconds long, suitable for a music video clip."
    )

    logger.info("Requesting Lyria music generation…")
    model_candidates = [settings.music_model]
    if settings.music_allow_fallback:
        # Optional legacy fallback path (disabled by default).
        model_candidates.extend(_candidate_models(settings.music_model))
    response = None
    last_error: ClientError | None = None

    # On quota (429) it usually clears quickly; retry a bit before switching models.
    max_quota_retries = 3
    base_sleep_s = 12.0

    for model in model_candidates:
        for attempt in range(max_quota_retries + 1):
            try:
                response = await client.aio.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO", "TEXT"],
                    ),
                )
                break
            except ClientError as e:
                last_error = e

                if _is_quota_exhausted(e) and attempt < max_quota_retries:
                    sleep_s = min(90.0, base_sleep_s * (2**attempt))
                    logger.warning(
                        "Music quota exhausted for %s (attempt %d/%d). Sleeping %.0fs. Error: %s",
                        model,
                        attempt + 1,
                        max_quota_retries + 1,
                        sleep_s,
                        e,
                    )
                    await asyncio.sleep(sleep_s)
                    continue

                if _is_not_found_or_no_access(e):
                    logger.warning("Music model unavailable (%s): %s", model, e)
                    if not settings.music_allow_fallback:
                        break
                    break

                raise

        if response:
            break

    settings.tmp_dir.mkdir(parents=True, exist_ok=True)
    audio_path = settings.tmp_dir / f"music_{uuid4().hex[:8]}.mp3"

    if response:
        for part in response.candidates[0].content.parts:
            if part.inline_data and part.inline_data.mime_type.startswith("audio/"):
                audio_path.write_bytes(part.inline_data.data)
                logger.info(
                    "Music saved to %s (%d bytes)", audio_path, audio_path.stat().st_size
                )
                return audio_path

    if last_error:
        raise RuntimeError(
            "Lyria Pro generation failed. "
            f"model={settings.music_model}. Last error: {last_error}"
        ) from last_error
    raise RuntimeError("Lyria did not return audio data")
