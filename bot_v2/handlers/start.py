"""Entry point handlers: /start, /help.

/start sends a wow-effect (admin-set sticker/meme, or default slot animation)
then the interactive menu.
"""

from __future__ import annotations

import asyncio
import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot_v2.config import settings
from bot_v2.ui import (
    kb_main_menu,
    retro_welcome,
    header,
    DIVIDER_DOTS,
    E_CLIP,
    E_CHAR,
    E_MUSIC,
    E_VIDEO,
    E_FIRE,
    E_LIGHTNING,
    _prices,
)
from bot_v2 import welcome_store

logger = logging.getLogger(__name__)
router = Router()


async def _send_welcome_effect(message: Message) -> None:
    """Send a wow-effect before the main menu.

    Priority:
    1. Admin-set media (sticker / photo / GIF / video) — from welcome_store
    2. Built-in 🎰 slot-machine animation (always works, very пацанский)
    """
    try:
        media = welcome_store.load()
        if media:
            file_id = media["file_id"]
            mtype = media["type"]
            if mtype == "sticker":
                await message.answer_sticker(file_id)
            elif mtype == "animation":
                await message.answer_animation(file_id)
            elif mtype == "photo":
                await message.answer_photo(file_id)
            elif mtype == "video":
                await message.answer_video(file_id)
            else:
                await message.answer_dice(emoji="🎰")
        else:
            await message.answer_dice(emoji="🎰")
        await asyncio.sleep(0.8)
    except Exception as e:
        logger.warning("Welcome effect failed (non-critical): %s", e)


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    name = message.from_user.first_name if message.from_user else "братан"
    uid = message.from_user.id if message.from_user else 0
    is_admin = bool(settings.admin_chat_id and uid == settings.admin_chat_id)

    # 1. Wow-effect
    await _send_welcome_effect(message)

    # 2. Main menu (this message gets edited on navigation)
    text = retro_welcome(name or "братан")
    kb = kb_main_menu(is_admin=is_admin)
    await message.answer(text, reply_markup=kb, parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    text = (
        f"{header('ПОМОЩЬ')}\n"
        f"\n"
        f"<b>Как тут всё устроено:</b>\n"
        f"\n"
        f"  {E_CLIP} <b>/start</b> — главное меню\n"
        f"  {E_CHAR} Жми кнопки — навигация прямо тут\n"
        f"  {E_MUSIC} Кинь <b>голосовое</b> — расшифрую\n"
        f"  {E_VIDEO} Всё создаётся в <b>приложении</b>\n"
        f"\n"
        f"{DIVIDER_DOTS}\n"
        f"\n"
        f"{E_LIGHTNING} <b>Быстрый старт:</b>\n"
        f"  1. Создай персонажа (загрузи фото)\n"
        f"  2. Сгенери сценарий\n"
        f"  3. Сгенери музыку\n"
        f"  4. Сгенери видеосцены\n"
        f"  5. Собери клип!\n"
        f"\n"
        f"{E_FIRE} <i>Новым пацанам — {_prices()['bonus']} руб. на старте!</i>"
    )
    uid = message.from_user.id if message.from_user else 0
    is_admin = bool(settings.admin_chat_id and uid == settings.admin_chat_id)
    await message.answer(text, reply_markup=kb_main_menu(is_admin=is_admin), parse_mode="HTML")
