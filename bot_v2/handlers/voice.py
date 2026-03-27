"""Voice message handler: transcribe with Gemini, send text back."""

from __future__ import annotations

import logging
from io import BytesIO

from aiogram import F, Router
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from google import genai
from google.genai import types

from bot_v2.config import settings

logger = logging.getLogger(__name__)
router = Router()


async def _transcribe(message: Message) -> str:
    voice = message.voice
    if not voice:
        raise ValueError("No voice")

    bot = message.bot
    if not bot:
        raise RuntimeError("No bot")

    file = await bot.get_file(voice.file_id)
    if not file.file_path:
        raise RuntimeError("No file path")

    buf = BytesIO()
    await bot.download_file(file.file_path, buf)
    audio_bytes = buf.getvalue()

    client = genai.Client(vertexai=True, api_key=settings.vertex_api_key)
    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=[
            types.Content(parts=[
                types.Part.from_bytes(data=audio_bytes, mime_type="audio/ogg"),
                types.Part(text="Transcribe this voice message into Russian text. Return ONLY the transcription."),
            ])
        ],
    )
    return response.text.strip()


@router.message(F.voice)
async def handle_voice(message: Message) -> None:
    await message.answer("Секунду, слушаю войс...")
    try:
        text = await _transcribe(message)
    except Exception:
        logger.exception("Voice transcription failed")
        await message.answer("Не разобрал, чё ты наговорил. Кинь текстом лучше, а?")
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="Открыть приложение",
            web_app=WebAppInfo(url=settings.webapp_url),
        )]
    ])
    await message.answer(
        f"Понял тебя: «{text}»\n\nОткрой приложуху — там используй эту тему.",
        reply_markup=kb,
    )
