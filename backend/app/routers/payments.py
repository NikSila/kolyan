import logging
from datetime import datetime, timezone

import aiohttp
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Payment, PaymentStatus, User
from backend.app.schemas import BalanceOut, PaymentOut, TopUpRequest, TopUpResponse

logger = logging.getLogger(__name__)

router = APIRouter()


async def _get_user(tg_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")
    return user


@router.get("/balance", response_model=BalanceOut)
async def balance(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Payment)
        .where(Payment.user_id == user.id)
        .order_by(Payment.created_at.desc())
        .limit(20)
    )
    payments = [
        PaymentOut(
            id=p.id,
            amount=p.amount,
            status=p.status.value,
            created_at=p.created_at,
        )
        for p in result.scalars().all()
    ]
    return BalanceOut(balance=user.balance, payments=payments)


@router.post("/topup", response_model=TopUpResponse, status_code=201)
async def topup(
    body: TopUpRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    payment = Payment(
        user_id=user.id,
        amount=body.amount,
        status=PaymentStatus.PENDING,
    )
    db.add(payment)
    await db.commit()
    await db.refresh(payment)

    payment_url = f"{settings.tinkoff_payment_url}?payment_id={payment.id}&amount={payment.amount}"

    if settings.admin_chat_id:
        await _notify_admin(user, payment)

    return TopUpResponse(
        payment_id=payment.id,
        amount=payment.amount,
        payment_url=payment_url,
    )


async def _notify_admin(user: User, payment: Payment) -> None:
    """Send payment confirmation request to admin via Telegram Bot API."""
    try:
        name = f"@{user.username}" if user.username else f"tg:{user.tg_id}"
        text = (
            f"Заявка на пополнение #{payment.id}\n"
            f"Пользователь: {name}\n"
            f"Сумма: {payment.amount} руб."
        )
        keyboard = {
            "inline_keyboard": [[
                {"text": "Подтвердить", "callback_data": f"pay_confirm:{payment.id}"},
                {"text": "Отклонить", "callback_data": f"pay_reject:{payment.id}"},
            ]]
        }
        url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json={
                "chat_id": settings.admin_chat_id,
                "text": text,
                "reply_markup": keyboard,
            }) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    logger.error("Failed to notify admin: %s", body)
    except Exception:
        logger.exception("Admin notification failed")


@router.post("/{payment_id}/confirm")
async def confirm_payment(
    payment_id: int,
    body: dict,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(404, "Payment not found")
    if payment.status != PaymentStatus.PENDING:
        raise HTTPException(400, "Payment already processed")

    payment.status = PaymentStatus.CONFIRMED
    payment.confirmed_at = datetime.now(timezone.utc)
    payment.confirmed_by = body.get("admin_id")

    result = await db.execute(select(User).where(User.id == payment.user_id))
    user = result.scalar_one()
    user.balance += payment.amount

    await db.commit()
    return {"status": "confirmed", "payment_id": payment.id, "tg_id": user.tg_id, "amount": payment.amount}


@router.post("/{payment_id}/reject")
async def reject_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Payment).where(Payment.id == payment_id))
    payment = result.scalar_one_or_none()
    if payment is None:
        raise HTTPException(404, "Payment not found")
    if payment.status != PaymentStatus.PENDING:
        raise HTTPException(400, "Payment already processed")

    payment.status = PaymentStatus.REJECTED
    await db.commit()
    return {"status": "rejected", "payment_id": payment.id}
