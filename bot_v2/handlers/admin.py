"""Admin payment confirmation flow via inline keyboards.

Payment notifications still send new messages (they're push events).
Stats are handled by the menu system now.
"""

from __future__ import annotations

import logging

import aiohttp
from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bot_v2.config import settings
from bot_v2.ui import (
    header,
    E_CHECK,
    E_CROSS,
    E_MONEY,
    E_BACK,
    DIVIDER_DOTS,
)

logger = logging.getLogger(__name__)
router = Router()


async def notify_admin_payment(
    bot, user_tg_id: int, username: str | None, amount: int, payment_id: int
) -> None:
    """Send payment confirmation request to admin chat."""
    if not settings.admin_chat_id:
        logger.warning("ADMIN_CHAT_ID not set, skipping payment notification")
        return

    name = f"@{username}" if username else f"tg_id:{user_tg_id}"
    text = (
        f"{header('ЗАЯВКА НА ПОПОЛНЕНИЕ')}\n"
        f"\n"
        f"  {E_MONEY} <b>Сумма:</b> {amount} руб.\n"
        f"  👤 <b>Пользователь:</b> {name}\n"
        f"  🆔 <b>ID заявки:</b> #{payment_id}\n"
        f"\n"
        f"{DIVIDER_DOTS}"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"{E_CHECK} Подтвердить", callback_data=f"pay_confirm:{payment_id}"),
            InlineKeyboardButton(text=f"{E_CROSS} Отклонить", callback_data=f"pay_reject:{payment_id}"),
        ]
    ])

    await bot.send_message(settings.admin_chat_id, text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("pay_confirm:"))
async def on_confirm(callback: CallbackQuery) -> None:
    try:
        payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]
        admin_id = callback.from_user.id if callback.from_user else 0

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.backend_url}/api/payments/{payment_id}/confirm",
                json={"admin_id": admin_id},
            ) as resp:
                if resp.status == 200:
                    data = None
                    try:
                        data = await resp.json()
                    except Exception:
                        pass

                    await callback.answer("Подтверждено!")
                    if callback.message:
                        try:
                            new_text = (
                                f"{header('ПОПОЛНЕНИЕ ПОДТВЕРЖДЕНО')}\n"
                                f"\n"
                                f"  {E_CHECK} Заявка <b>#{payment_id}</b>\n"
                                f"  Подтвердил: admin {admin_id}\n"
                            )
                            await callback.message.edit_text(new_text, parse_mode="HTML")
                        except Exception:
                            logger.warning("Failed to edit admin message for payment %s", payment_id)

                    tg_id = data.get("tg_id") if isinstance(data, dict) else None
                    amount = data.get("amount", 0) if isinstance(data, dict) else 0
                    if tg_id and callback.bot:
                        msg = (
                            f"{E_MONEY} <b>Бабки дошли!</b>\n"
                            f"\n"
                            f"  +{amount} руб. на счету.\n"
                            f"  Погнали творить!"
                        )
                        await callback.bot.send_message(tg_id, msg, parse_mode="HTML")
                else:
                    text = await resp.text()
                    logger.error("Payment confirm failed: %s %s", resp.status, text[:500])
                    await callback.answer(f"Ошибка: {resp.status}", show_alert=True)
    except Exception as e:
        logger.exception("Payment confirm handler crashed: %s", e)
        await callback.answer("Ошибка подтверждения", show_alert=True)


@router.callback_query(F.data.startswith("pay_reject:"))
async def on_reject(callback: CallbackQuery) -> None:
    try:
        payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.backend_url}/api/payments/{payment_id}/reject",
            ) as resp:
                if resp.status == 200:
                    await callback.answer("Отклонено")
                    if callback.message:
                        try:
                            new_text = (
                                f"{header('ПОПОЛНЕНИЕ ОТКЛОНЕНО')}\n"
                                f"\n"
                                f"  {E_CROSS} Заявка <b>#{payment_id}</b> отклонена.\n"
                            )
                            await callback.message.edit_text(new_text, parse_mode="HTML")
                        except Exception:
                            logger.warning("Failed to edit reject message %s", payment_id)
                else:
                    text = await resp.text()
                    logger.error("Payment reject failed: %s %s", resp.status, text[:500])
                    await callback.answer("Ошибка отклонения", show_alert=True)
    except Exception as e:
        logger.exception("Payment reject handler crashed: %s", e)
        await callback.answer("Ошибка отклонения", show_alert=True)
