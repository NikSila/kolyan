"""Voice-to-text transcription using Google Gemini."""

from __future__ import annotations

import logging
from io import BytesIO

from aiogram.types import Message
from google import genai
from google.genai import types

from bot.config import settings

logger = logging.getLogger(__name__)


async def transcribe_voice(message: Message) -> str:
    """Download a Telegram voice message and transcribe it with Gemini."""
    voice = message.voice
    if voice is None:
        raise ValueError("Message has no voice attachment")

    bot = message.bot
    if bot is None:
        raise RuntimeError("Bot instance not available on message")

    file = await bot.get_file(voice.file_id)
    if not file.file_path:
        raise RuntimeError("Could not get file path from Telegram")

    buf = BytesIO()
    await bot.download_file(file.file_path, buf)
    audio_bytes = buf.getvalue()

    client = genai.Client(vertexai=True, api_key=settings.vertex_api_key)

    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=[
            types.Content(
                parts=[
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/ogg"),
                    types.Part(
                        text="Transcribe this voice message into Russian text. "
                        "Return ONLY the transcription, nothing else."
                    ),
                ]
            )
        ],
    )

    text = response.text.strip()
    logger.info("Transcribed voice message: %s", text[:100])
    return text
