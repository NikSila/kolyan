"""Admin payment confirmation flow via inline keyboards."""

from __future__ import annotations

import logging

import aiohttp
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery
from aiogram.types import Message

from bot_v2.config import settings

logger = logging.getLogger(__name__)
router = Router()


async def _load_admin_stats(admin_id: int) -> dict | None:
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{settings.backend_url}/api/payments/admin/statistics",
            json={"admin_id": admin_id},
        ) as resp:
            if resp.status != 200:
                text = await resp.text()
                logger.error("Admin stats failed: status=%s body=%s", resp.status, text[:500])
                return None
            return await resp.json()


def _format_stats_message(data: dict) -> str:
    return (
        "📊 Statistics\n"
        f"Users: {data.get('users_count', 0)}\n"
        f"Scripts: {data.get('scripts_count', 0)}\n"
        f"Assets total: {data.get('assets_total', 0)}\n"
        f"- Music: {data.get('music_count', 0)}\n"
        f"- Video: {data.get('video_count', 0)}\n"
        f"- Clips: {data.get('clip_count', 0)}\n"
        f"Video jobs: {data.get('video_jobs_done', 0)}/{data.get('video_jobs_total', 0)} done, "
        f"{data.get('video_jobs_failed', 0)} failed\n"
        f"Users balance total: {data.get('total_users_balance', 0)} ₽\n"
        f"Confirmed topups sum: {data.get('payments_confirmed_sum', 0)} ₽\n\n"
        "Pricing:\n"
        f"- Script: {data.get('pricing', {}).get('script', 0)} ₽\n"
        f"- Music: {data.get('pricing', {}).get('music', 0)} ₽\n"
        f"- Video scene: {data.get('pricing', {}).get('video_scene', 0)} ₽\n"
        f"- Clip: {data.get('pricing', {}).get('clip', 0)} ₽"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if not message.from_user or message.from_user.id != settings.admin_chat_id:
        await message.answer("Недоступно")
        return
    try:
        data = await _load_admin_stats(message.from_user.id)
        if data is None:
            await message.answer("Ошибка получения статистики")
            return
        await message.answer(_format_stats_message(data))
    except Exception as e:
        logger.exception("Admin /stats handler crashed: %s", e)
        await message.answer("Ошибка статистики (server error)")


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
    try:
        payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]
        admin_id = callback.from_user.id if callback.from_user else 0

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.backend_url}/api/payments/{payment_id}/confirm",
                json={"admin_id": admin_id},
            ) as resp:
                text = await resp.text()
                if resp.status == 200:
                    data = None
                    try:
                        data = await resp.json()
                    except Exception:
                        # resp.text() already consumed, keep fallback.
                        pass

                    await callback.answer("Подтверждено!")
                    if callback.message and callback.message.text:
                        try:
                            await callback.message.edit_text(  # type: ignore[union-attr]
                                callback.message.text
                                + f"\n\nПодтверждено админом (id:{admin_id})",  # type: ignore[union-attr]
                            )
                        except Exception:
                            logger.warning("Failed to edit admin message for payment %s", payment_id)

                    tg_id = data.get("tg_id") if isinstance(data, dict) else None
                    amount = data.get("amount", 0) if isinstance(data, dict) else 0
                    if tg_id and callback.bot:
                        await callback.bot.send_message(
                            tg_id,
                            f"Братан, бабки дошли! +{amount} на счету.",
                        )
                else:
                    logger.error(
                        "Payment confirm failed: payment_id=%s status=%s body=%s",
                        payment_id,
                        resp.status,
                        text[:500],
                    )
                    await callback.answer(
                        f"Ошибка подтверждения: {resp.status}",
                        show_alert=True,
                    )
    except Exception as e:
        logger.exception("Payment confirm handler crashed: %s", e)
        await callback.answer("Ошибка подтверждения (server error)", show_alert=True)


@router.callback_query(F.data.startswith("pay_reject:"))
async def on_reject(callback: CallbackQuery) -> None:
    try:
        payment_id = int(callback.data.split(":")[1])  # type: ignore[union-attr]

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{settings.backend_url}/api/payments/{payment_id}/reject",
            ) as resp:
                text = await resp.text()
                if resp.status == 200:
                    await callback.answer("Отклонено")
                    if callback.message and callback.message.text:
                        try:
                            await callback.message.edit_text(  # type: ignore[union-attr]
                                callback.message.text + "\n\nОтклонено.",  # type: ignore[union-attr]
                            )
                        except Exception:
                            logger.warning("Failed to edit admin message for payment reject %s", payment_id)
                else:
                    logger.error(
                        "Payment reject failed: payment_id=%s status=%s body=%s",
                        payment_id,
                        resp.status,
                        text[:500],
                    )
                    await callback.answer("Ошибка отклонения", show_alert=True)
    except Exception as e:
        logger.exception("Payment reject handler crashed: %s", e)
        await callback.answer("Ошибка отклонения (server error)", show_alert=True)


@router.callback_query(F.data == "admin_stats")
async def on_admin_stats(callback: CallbackQuery) -> None:
    if not callback.from_user or callback.from_user.id != settings.admin_chat_id:
        await callback.answer("Недоступно", show_alert=True)
        return
    try:
        data = await _load_admin_stats(callback.from_user.id)
        if data is None:
            await callback.answer("Ошибка получения статистики", show_alert=True)
            return
        await callback.answer("Готово")
        if callback.message:
            await callback.message.answer(_format_stats_message(data))
    except Exception as e:
        logger.exception("Admin stats handler crashed: %s", e)
        await callback.answer("Ошибка статистики (server error)", show_alert=True)
