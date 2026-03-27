"""Admin payment confirmation flow via inline keyboards."""

from __future__ import annotations

import logging

import aiohttp
from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot_v2.config import settings

logger = logging.getLogger(__name__)
router = Router()


async def notify_admin_payment(bot, user_tg_id: int, username: str | None, amount: int, payment_id: int) -> None:
    """Send payment confirmation request to admin chat."""
    if not settings.admin_chat_id:
        logger.warning("ADMIN_CHAT_ID not set, skipping payment notification")
        return

    from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="Подтвердить", callback_data=f"pay_confirm:{payment_id}"),
            InlineKeyboardButton(text="Отклонить", callback_data=f"pay_reject:{payment_id}"),
        ]
    ])

    name = f"@{username}" if username else f"tg_id:{user_tg_id}"
    await bot.send_message(
        settings.admin_chat_id,
        f"Заявка на пополнение #{payment_id}\n"
        f"Пользователь: {name}\n"
        f"Сумма: {amount} руб.",
        reply_markup=kb,
    )


@router.callback_query(F.data.startswith("pay_confirm:"))
async def on_confirm(callback: CallbackQuery) -> None:
    payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]
    admin_id = callback.from_user.id if callback.from_user else 0

    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{settings.backend_url}/api/payments/{payment_id}/confirm",
            json={"admin_id": admin_id},
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                await callback.answer("Подтверждено!")
                await callback.message.edit_text(  # type: ignore[union-attr]
                    callback.message.text + f"\n\nПодтверждено админом (id:{admin_id})",  # type: ignore[union-attr]
                )
                tg_id = data.get("tg_id")
                amount = data.get("amount", 0)
                if tg_id and callback.bot:
                    await callback.bot.send_message(
                        tg_id,
                        f"Братан, бабки дошли! +{amount} на счету.",
                    )
            else:
                await callback.answer("Ошибка подтверждения", show_alert=True)


@router.callback_query(F.data.startswith("pay_reject:"))
async def on_reject(callback: CallbackQuery) -> None:
    payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]

    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{settings.backend_url}/api/payments/{payment_id}/reject",
        ) as resp:
            if resp.status == 200:
                await callback.answer("Отклонено")
                await callback.message.edit_text(  # type: ignore[union-attr]
                    callback.message.text + "\n\nОтклонено.",  # type: ignore[union-attr]
                )
            else:
                await callback.answer("Ошибка", show_alert=True)
