import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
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


def _resolve_asset_file_path(file_url: str) -> Path:
    # file_url looks like: /media/music/{id}.mp3
    relative = file_url.lstrip("/").removeprefix("media/")
    return settings.media_dir / relative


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
        language = script.language or "ru"
    else:
        language = "ru"

    try:
        tmp_path = await generate_music(music_prompt, lyrics, language=language)
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from e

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


@router.post("/upload", response_model=AssetOut, status_code=201)
async def upload_music(
    file: UploadFile = File(...),
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    suffix = Path(file.filename or "track.mp3").suffix.lower()
    if suffix not in {".mp3", ".wav", ".m4a", ".aac", ".ogg"}:
        raise HTTPException(400, "Unsupported audio format")

    asset = Asset(
        user_id=user.id,
        type=AssetType.MUSIC,
        title=f"Uploaded — {(file.filename or 'track')[:60]}",
        script_id=None,
        file_url="",
    )
    db.add(asset)
    await db.flush()

    music_dir = settings.media_dir / "music"
    music_dir.mkdir(parents=True, exist_ok=True)
    dest = music_dir / f"{asset.id}{suffix}"
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Empty file")
    dest.write_bytes(raw)

    asset.file_url = f"/media/music/{asset.id}{suffix}"
    await db.commit()
    await db.refresh(asset)
    return asset


@router.delete("/{id}", status_code=204)
async def delete_music(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.id == id, Asset.user_id == user.id, Asset.type == AssetType.MUSIC)
    )
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(404, "Music not found")

    try:
        file_path = _resolve_asset_file_path(asset.file_url)
        if file_path.exists():
            file_path.unlink()
    except Exception:
        pass

    await db.delete(asset)
    await db.commit()
