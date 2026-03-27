import shutil

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Asset, AssetType, Script, User
from backend.app.schemas import AssetOut, MusicGenerateRequest
from backend.app.services.music_gen import generate_music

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
async def list_music(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.user_id == user.id, Asset.type == AssetType.MUSIC)
    )
    return result.scalars().all()


@router.post("/generate", response_model=AssetOut, status_code=201)
async def generate(
    body: MusicGenerateRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    _check_balance(user, settings.price_music)

    music_prompt = body.music_prompt
    lyrics = body.lyrics

    if body.script_id:
        result = await db.execute(
            select(Script).where(Script.id == body.script_id, Script.user_id == user.id)
        )
        script = result.scalar_one_or_none()
        if script is None:
            raise HTTPException(404, "Script not found")
        music_prompt = script.music_prompt
        lyrics = script.lyrics

    tmp_path = await generate_music(music_prompt, lyrics)

    user.balance -= settings.price_music
    asset = Asset(
        user_id=user.id,
        type=AssetType.MUSIC,
        title=f"Music — {music_prompt[:60]}",
        script_id=body.script_id,
        file_url="",
    )
    db.add(asset)
    await db.flush()

    music_dir = settings.media_dir / "music"
    music_dir.mkdir(parents=True, exist_ok=True)
    dest = music_dir / f"{asset.id}.mp3"
    shutil.move(str(tmp_path), str(dest))

    asset.file_url = f"/media/music/{asset.id}.mp3"
    await db.commit()
    await db.refresh(asset)
    return asset
