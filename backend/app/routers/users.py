from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Asset, AssetType, Character, Script, User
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


@router.get("/by-tg/{tg_id}")
async def get_by_tg_id(tg_id: int, db: AsyncSession = Depends(get_db)):
    """Internal endpoint for the bot to fetch user profile by Telegram ID."""
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")
    return {
        "tg_id": user.tg_id,
        "username": user.username,
        "first_name": user.first_name,
        "balance": user.balance,
    }


@router.get("/by-tg/{tg_id}/counts")
async def get_user_counts(tg_id: int, db: AsyncSession = Depends(get_db)):
    """Internal endpoint for the bot to fetch asset counts."""
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        return {"scripts": 0, "music": 0, "videos": 0, "clips": 0, "characters": 0, "balance": 0}

    scripts_q = await db.execute(
        select(func.count()).select_from(Script).where(Script.user_id == user.id)
    )
    chars_q = await db.execute(
        select(func.count()).select_from(Character).where(Character.user_id == user.id)
    )

    counts = {}
    for atype, key in [(AssetType.MUSIC, "music"), (AssetType.VIDEO, "videos"), (AssetType.CLIP, "clips")]:
        q = await db.execute(
            select(func.count()).select_from(Asset).where(Asset.user_id == user.id, Asset.type == atype)
        )
        counts[key] = q.scalar() or 0

    return {
        "scripts": scripts_q.scalar() or 0,
        "characters": chars_q.scalar() or 0,
        "balance": user.balance,
        **counts,
    }
