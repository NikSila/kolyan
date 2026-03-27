"""Admin handler for setting the welcome sticker / meme / GIF.

Admin sends a sticker, photo, GIF, or video → bot saves it as the welcome effect.
/clear_welcome → revert to default 🎰 slot animation.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from bot_v2.config import settings
from bot_v2 import welcome_store
from bot_v2.ui import header, E_CHECK, E_CROSS, E_FIRE, DIVIDER_DOTS

logger = logging.getLogger(__name__)
router = Router()


def _is_admin(message: Message) -> bool:
    uid = message.from_user.id if message.from_user else 0
    return bool(settings.admin_chat_id and uid == settings.admin_chat_id)


# ─── Sticker from admin ─────────────────────────────────────────

@router.message(F.sticker)
async def handle_sticker(message: Message) -> None:
    if not _is_admin(message):
        return  # Non-admin stickers — ignore silently

    file_id = message.sticker.file_id  # type: ignore[union-attr]
    welcome_store.save("sticker", file_id)

    await message.reply(
        f"{E_CHECK} <b>Приветственный стикер обновлён!</b>\n"
        f"\n"
        f"Теперь все юзеры при /start увидят этот стикер.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Чтобы сбросить → /clear_welcome</i>",
        parse_mode="HTML",
    )


# ─── Photo from admin ───────────────────────────────────────────

@router.message(F.photo)
async def handle_photo(message: Message) -> None:
    if not _is_admin(message):
        return

    # Take the largest photo version
    file_id = message.photo[-1].file_id  # type: ignore[index]
    welcome_store.save("photo", file_id)

    await message.reply(
        f"{E_CHECK} <b>Приветственный мем обновлён!</b>\n"
        f"\n"
        f"Фото будет отправляться при /start.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Чтобы сбросить → /clear_welcome</i>",
        parse_mode="HTML",
    )


# ─── Animation (GIF) from admin ─────────────────────────────────

@router.message(F.animation)
async def handle_animation(message: Message) -> None:
    if not _is_admin(message):
        return

    file_id = message.animation.file_id  # type: ignore[union-attr]
    welcome_store.save("animation", file_id)

    await message.reply(
        f"{E_CHECK} <b>Приветственная гифка обновлена!</b>\n"
        f"\n"
        f"GIF будет отправляться при /start.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Чтобы сбросить → /clear_welcome</i>",
        parse_mode="HTML",
    )


# ─── Video from admin ───────────────────────────────────────────

@router.message(F.video)
async def handle_video(message: Message) -> None:
    if not _is_admin(message):
        return

    file_id = message.video.file_id  # type: ignore[union-attr]
    welcome_store.save("video", file_id)

    await message.reply(
        f"{E_CHECK} <b>Приветственное видео обновлено!</b>\n"
        f"\n"
        f"Видос будет отправляться при /start.\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"<i>Чтобы сбросить → /clear_welcome</i>",
        parse_mode="HTML",
    )


# ─── Clear welcome ──────────────────────────────────────────────

@router.message(Command("clear_welcome"))
async def cmd_clear_welcome(message: Message) -> None:
    if not _is_admin(message):
        await message.answer("Недоступно")
        return

    welcome_store.clear()
    await message.answer(
        f"{E_FIRE} <b>Приветствие сброшено!</b>\n"
        f"\n"
        f"Теперь при /start будет крутиться слот 🎰",
        parse_mode="HTML",
    )
