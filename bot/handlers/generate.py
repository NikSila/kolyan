"""Handlers for text/voice clip generation requests."""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import FSInputFile, Message

from bot.services.pipeline import run_pipeline
from bot.services.voice_stt import transcribe_voice

logger = logging.getLogger(__name__)
router = Router()

PROCESSING_LOCK: set[int] = set()


async def _handle_generation(message: Message, user_prompt: str) -> None:
    user_id = message.from_user.id if message.from_user else 0

    if user_id in PROCESSING_LOCK:
        await message.answer(
            "Э, братан, я ещё прошлый клип доделываю! Погоди чутка."
        )
        return

    PROCESSING_LOCK.add(user_id)
    try:

        async def on_status(text: str) -> None:
            await message.answer(text)

        final_path, script = await run_pipeline(user_prompt, on_status=on_status)

        await message.answer_video(
            video=FSInputFile(final_path, filename=f"{script.title}.mp4"),
            caption=script.kolyan_message,
        )

        final_path.unlink(missing_ok=True)

    except Exception:
        logger.exception("Pipeline failed for user %s", user_id)
        await message.answer(
            "Блин, братан, что-то пошло не так. "
            "Попробуй ещё раз или скинь другую тему. 🤷"
        )
    finally:
        PROCESSING_LOCK.discard(user_id)


@router.message(F.voice)
async def handle_voice(message: Message) -> None:
    """Transcribe voice message, then run the pipeline."""
    await message.answer("Секунду, братан, слушаю твой войс… 🎧")
    try:
        user_prompt = await transcribe_voice(message)
        await message.answer(f"Понял тебя: «{user_prompt}»\nЩас замутим!")
    except Exception:
        logger.exception("Voice transcription failed")
        await message.answer(
            "Не разобрал, чё ты там наговорил. "
            "Кинь текстом лучше, а?"
        )
        return

    await _handle_generation(message, user_prompt)


@router.message(F.text)
async def handle_text(message: Message) -> None:
    """Take text prompt and run the full pipeline."""
    user_prompt = message.text or ""
    if len(user_prompt) < 3:
        await message.answer("Братан, кинь нормальную тему для клипа, а не это.")
        return

    await _handle_generation(message, user_prompt)
