"""Voice message handler: transcribe with Gemini, offer to use in app."""

from __future__ import annotations

import logging
from io import BytesIO

from aiogram import F, Router
from aiogram.types import Message
from google import genai
from google.genai import types

from bot_v2.config import settings
from bot_v2.ui import (
    header,
    quote_block,
    btn_webapp,
    btn,
    webapp_url_valid,
    DIVIDER_DOTS,
    E_MUSIC,
    E_PHONE,
    E_BACK,
    E_CLOCK,
    E_CHECK,
)
from aiogram.types import InlineKeyboardMarkup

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
    # Send "listening" indicator
    processing_text = (
        f"{E_CLOCK} <b>Секунду, слушаю войс...</b>\n"
        f"\n"
        f"<i>Расшифровываю через AI</i>"
    )
    status_msg = await message.answer(processing_text, parse_mode="HTML")

    try:
        text = await _transcribe(message)
    except Exception:
        logger.exception("Voice transcription failed")
        error_text = (
            f"{header('ОШИБКА')}\n"
            f"\n"
            f"Не разобрал, чё ты наговорил.\n"
            f"Кинь текстом лучше, братан."
        )
        rows = [[btn(f"{E_BACK} Главное меню", "menu:main")]]
        try:
            await status_msg.edit_text(
                error_text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
                parse_mode="HTML",
            )
        except Exception:
            await message.answer(error_text, parse_mode="HTML")
        return

    result_text = (
        f"{E_CHECK} <b>Расшифровка готова!</b>\n"
        f"\n"
        f"{quote_block(text)}\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Используй эту тему в приложении\n"
        f"для создания сценария или клипа</i>"
    )

    rows = []
    if webapp_url_valid():
        rows.append([btn_webapp(f"{E_PHONE} Открыть приложение")])
    rows.append([btn(f"{E_BACK} Главное меню", "menu:main")])

    try:
        await status_msg.edit_text(
            result_text,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
            parse_mode="HTML",
        )
    except Exception:
        await message.answer(
            result_text,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
            parse_mode="HTML",
        )
