"""Music generation service using Google Lyria via the Gemini API."""

from __future__ import annotations

import logging
from pathlib import Path
from uuid import uuid4

from google.genai import types

from backend.app.config import settings
from backend.app.services.genai_client import make_client

logger = logging.getLogger(__name__)


async def generate_music(music_prompt: str, lyrics: str) -> Path:
    """Generate a music track matching the given style and lyrics.

    Returns the path to the saved audio file (mp3).
    """
    client = make_client()

    prompt = (
        f"Generate a song in the following style: {music_prompt}\n\n"
        f"Lyrics (in Russian):\n{lyrics}\n\n"
        "The song should be 30-60 seconds long, suitable for a music video clip."
    )

    logger.info("Requesting Lyria music generation…")

    response = await client.aio.models.generate_content(
        model=settings.lyria_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO", "TEXT"],
        ),
    )

    settings.tmp_dir.mkdir(parents=True, exist_ok=True)
    audio_path = settings.tmp_dir / f"music_{uuid4().hex[:8]}.mp3"

    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("audio/"):
            audio_path.write_bytes(part.inline_data.data)
            logger.info(
                "Music saved to %s (%d bytes)", audio_path, audio_path.stat().st_size
            )
            return audio_path

    raise RuntimeError("Lyria did not return audio data")
