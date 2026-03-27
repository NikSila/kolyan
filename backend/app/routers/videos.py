import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Asset, AssetType, Character, User
from backend.app.schemas import AssetOut, VideoGenerateRequest
from backend.app.services.video_gen import generate_video

router = APIRouter()


async def _get_user(tg_id: int, db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(404, "User not found")
    return user


def _check_balance(user: User, price: int) -> None:
    if user.balance < price:
        raise HTTPException(402, "Insufficient balance")


@router.get("/", response_model=list[AssetOut])
async def list_videos(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.user_id == user.id, Asset.type == AssetType.VIDEO)
    )
    return result.scalars().all()


@router.post("/generate", response_model=AssetOut, status_code=201)
async def generate(
    body: VideoGenerateRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    _check_balance(user, settings.price_video)

    ref_paths: list[Path] = []
    if body.character_ids:
        result = await db.execute(
            select(Character).where(Character.id.in_(body.character_ids))
        )
        for ch in result.scalars().all():
            if ch.image_url:
                file_path = settings.media_dir / ch.image_url.lstrip("/").removeprefix("media/")
                if file_path.exists():
                    ref_paths.append(file_path)

    tmp_path = await generate_video(body.prompt, ref_paths or None)

    user.balance -= settings.price_video
    asset = Asset(
        user_id=user.id,
        type=AssetType.VIDEO,
        title=f"Video — {body.prompt[:60]}",
        script_id=body.script_id,
        file_url="",
    )
    db.add(asset)
    await db.flush()

    video_dir = settings.media_dir / "video"
    video_dir.mkdir(parents=True, exist_ok=True)
    dest = video_dir / f"{asset.id}.mp4"
    shutil.move(str(tmp_path), str(dest))

    asset.file_url = f"/media/video/{asset.id}.mp4"
    await db.commit()
    await db.refresh(asset)
    return asset
