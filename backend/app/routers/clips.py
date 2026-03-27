import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Asset, AssetType, User
from backend.app.schemas import AssetOut, ClipAssembleRequest
from backend.app.services.assembler import assemble_clip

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


def _resolve_asset_path(file_url: str) -> Path:
    """Convert a /media/... URL to the absolute filesystem path."""
    relative = file_url.lstrip("/")
    return settings.media_dir.parent / relative


@router.get("/", response_model=list[AssetOut])
async def list_clips(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.user_id == user.id, Asset.type == AssetType.CLIP)
    )
    return result.scalars().all()


@router.post("/assemble", response_model=AssetOut, status_code=201)
async def assemble(
    body: ClipAssembleRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    _check_balance(user, settings.price_clip)

    result = await db.execute(
        select(Asset).where(
            Asset.id.in_(body.video_ids),
            Asset.user_id == user.id,
            Asset.type == AssetType.VIDEO,
        )
    )
    video_assets = result.scalars().all()
    if len(video_assets) != len(body.video_ids):
        raise HTTPException(404, "One or more video assets not found")

    music_asset: Asset | None = None
    if body.music_id is not None:
        result = await db.execute(
            select(Asset).where(
                Asset.id == body.music_id,
                Asset.user_id == user.id,
                Asset.type == AssetType.MUSIC,
            )
        )
        music_asset = result.scalar_one_or_none()
        if music_asset is None:
            raise HTTPException(404, "Music asset not found")

    video_order = {vid: i for i, vid in enumerate(body.video_ids)}
    video_assets_sorted = sorted(video_assets, key=lambda a: video_order[a.id])

    video_paths = [_resolve_asset_path(a.file_url) for a in video_assets_sorted]
    audio_path = _resolve_asset_path(music_asset.file_url) if music_asset else None

    tmp_path = await assemble_clip(video_paths, audio_path)

    user.balance -= settings.price_clip
    asset = Asset(
        user_id=user.id,
        type=AssetType.CLIP,
        title="Assembled clip",
        file_url="",
    )
    db.add(asset)
    await db.flush()

    clip_dir = settings.media_dir / "clip"
    clip_dir.mkdir(parents=True, exist_ok=True)
    dest = clip_dir / f"{asset.id}.mp4"
    shutil.move(str(tmp_path), str(dest))

    asset.file_url = f"/media/clip/{asset.id}.mp4"
    await db.commit()
    await db.refresh(asset)
    return asset


@router.delete("/{id}", status_code=204)
async def delete_clip(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.id == id, Asset.user_id == user.id, Asset.type == AssetType.CLIP)
    )
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(404, "Clip not found")

    try:
        clip_path = _resolve_asset_path(asset.file_url)
        if clip_path.exists():
            clip_path.unlink()
    except Exception:
        pass

    await db.delete(asset)
    await db.commit()
