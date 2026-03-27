"""Main menu navigation — all transitions via edit_message (no new messages).

Every callback starting with 'menu:' is handled here.
The pattern: edit the same message text + keyboard on every button press.
"""

from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot_v2 import api_client
from bot_v2.config import settings
from bot_v2.ui import (
    admin_stats_text,
    admin_text,
    balance_text,
    characters_text,
    clips_text,
    create_clip_text,
    kb_admin,
    kb_back,
    kb_back_with,
    kb_create_clip,
    kb_main_menu,
    kb_smm,
    music_text,
    retro_about,
    retro_welcome,
    scripts_text,
    smm_main_text,
    videos_text,
    btn,
    btn_webapp,
    webapp_url_valid,
    E_PHONE,
    E_BACK,
)

logger = logging.getLogger(__name__)
router = Router()


def _is_admin(user_id: int | None) -> bool:
    return bool(user_id and settings.admin_chat_id and user_id == settings.admin_chat_id)


async def _safe_edit(callback: CallbackQuery, text: str, markup=None) -> None:
    """Edit message, swallowing 'message is not modified' errors."""
    try:
        if callback.message:
            await callback.message.edit_text(
                text,
                reply_markup=markup,
                parse_mode="HTML",
            )
    except Exception as e:
        if "message is not modified" not in str(e):
            logger.warning("edit_text failed: %s", e)
    await callback.answer()


def _section_kb(to: str = "menu:main") -> list[list]:
    """Common keyboard: open app + back."""
    rows = []
    if webapp_url_valid():
        rows.append([btn_webapp(f"{E_PHONE} Открыть в приложении")])
    rows.append([btn(f"{E_BACK} Назад", to)])
    return rows


# ─── Main Menu ───────────────────────────────────────────────────

@router.callback_query(F.data == "menu:main")
async def on_main_menu(callback: CallbackQuery) -> None:
    uid = callback.from_user.id if callback.from_user else None
    name = callback.from_user.first_name if callback.from_user else "братан"
    text = retro_welcome(name or "братан")
    kb = kb_main_menu(is_admin=_is_admin(uid))
    await _safe_edit(callback, text, kb)


# ─── Create Clip Wizard ─────────────────────────────────────────

@router.callback_query(F.data == "menu:create_clip")
async def on_create_clip(callback: CallbackQuery) -> None:
    await _safe_edit(callback, create_clip_text(), kb_create_clip())


# ─── Sections (with live counts) ────────────────────────────────

@router.callback_query(F.data == "menu:scripts")
async def on_scripts(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    kb = kb_back_with(_section_kb("menu:main"), to="menu:create_clip")
    # Override: back goes to create_clip if came from wizard, but we keep main for simplicity
    kb_rows = _section_kb("menu:main")
    await _safe_edit(
        callback,
        scripts_text(counts.get("scripts", 0)),
        _make_kb(kb_rows),
    )


@router.callback_query(F.data == "menu:characters")
async def on_characters(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    await _safe_edit(
        callback,
        characters_text(counts.get("characters", 0)),
        _make_kb(_section_kb("menu:main")),
    )


@router.callback_query(F.data == "menu:my_videos")
async def on_videos(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    await _safe_edit(
        callback,
        videos_text(counts.get("videos", 0)),
        _make_kb(_section_kb("menu:main")),
    )


@router.callback_query(F.data == "menu:my_music")
async def on_music(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    await _safe_edit(
        callback,
        music_text(counts.get("music", 0)),
        _make_kb(_section_kb("menu:main")),
    )


@router.callback_query(F.data == "menu:my_clips")
async def on_clips(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    await _safe_edit(
        callback,
        clips_text(counts.get("clips", 0)),
        _make_kb(_section_kb("menu:main")),
    )


# ─── Balance ─────────────────────────────────────────────────────

@router.callback_query(F.data == "menu:balance")
async def on_balance(callback: CallbackQuery) -> None:
    counts = await _get_counts(callback)
    kb_rows = _section_kb("menu:main")
    await _safe_edit(
        callback,
        balance_text(counts.get("balance", 0)),
        _make_kb(kb_rows),
    )


# ─── About ───────────────────────────────────────────────────────

@router.callback_query(F.data == "menu:about")
async def on_about(callback: CallbackQuery) -> None:
    await _safe_edit(callback, retro_about(), kb_back())


# ─── SMM ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "menu:smm")
async def on_smm(callback: CallbackQuery) -> None:
    await _safe_edit(callback, smm_main_text(), kb_smm())


# ─── Admin ───────────────────────────────────────────────────────

@router.callback_query(F.data == "menu:admin")
async def on_admin(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id if callback.from_user else None):
        await callback.answer("Недоступно", show_alert=True)
        return
    await _safe_edit(callback, admin_text(), kb_admin())


@router.callback_query(F.data == "admin:stats")
async def on_admin_stats(callback: CallbackQuery) -> None:
    uid = callback.from_user.id if callback.from_user else 0
    if not _is_admin(uid):
        await callback.answer("Недоступно", show_alert=True)
        return
    data = await api_client.get_admin_stats(uid)
    if data is None:
        await callback.answer("Ошибка загрузки статистики", show_alert=True)
        return
    await _safe_edit(callback, admin_stats_text(data), kb_back("menu:admin"))


# ─── Helpers ─────────────────────────────────────────────────────

async def _get_counts(callback: CallbackQuery) -> dict:
    tg_id = callback.from_user.id if callback.from_user else 0
    if not tg_id:
        return {}
    return await api_client.get_user_assets_count(tg_id)


def _make_kb(rows):
    from aiogram.types import InlineKeyboardMarkup
    return InlineKeyboardMarkup(inline_keyboard=rows)
