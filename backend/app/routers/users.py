from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import User
from backend.app.schemas import UserOut

router = APIRouter()


@router.get("/me", response_model=UserOut)
async def me(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    tg_id = user_data["id"]
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            tg_id=tg_id,
            username=user_data.get("username"),
            first_name=user_data.get("first_name"),
            balance=settings.new_user_bonus,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    return UserOut(
        tg_id=user.tg_id,
        username=user.username,
        first_name=user.first_name,
        balance=user.balance,
    )
