"""Music generation service using Google Lyria 3 Pro via the Gemini API."""

from __future__ import annotations

import logging
from pathlib import Path
from uuid import uuid4

from google import genai
from google.genai import types

from bot.config import settings
from bot.models.script import Script

logger = logging.getLogger(__name__)


async def generate_music(script: Script) -> Path:
    """Generate a music track for the given script.

    Returns the path to the saved audio file (mp3).
    """
    client = genai.Client(vertexai=True, api_key=settings.vertex_api_key)

    prompt = (
        f"Generate a song in the following style: {script.music_prompt}\n\n"
        f"Lyrics (in Russian):\n{script.lyrics}\n\n"
        "The song should be 30-60 seconds long, suitable for a music video clip."
    )

    logger.info("Requesting Lyria 3 Pro music generation…")

    response = await client.aio.models.generate_content(
        model=settings.lyria_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO", "TEXT"],
        ),
    )

    audio_path = settings.tmp_dir / f"music_{uuid4().hex[:8]}.mp3"

    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.mime_type.startswith("audio/"):
            audio_path.write_bytes(part.inline_data.data)
            logger.info("Music saved to %s (%d bytes)", audio_path, audio_path.stat().st_size)
            return audio_path

    raise RuntimeError("Lyria 3 Pro did not return audio data")
