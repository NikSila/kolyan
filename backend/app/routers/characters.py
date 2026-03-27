from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Character, User
from backend.app.schemas import CharacterCreate, CharacterOut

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


@router.get("/", response_model=list[CharacterOut])
async def list_characters(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Character).where(
            or_(Character.user_id == user.id, Character.is_default.is_(True))
        )
    )
    return result.scalars().all()


@router.post("/", response_model=CharacterOut, status_code=201)
async def create_character(
    body: CharacterCreate,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    _check_balance(user, settings.price_character)

    user.balance -= settings.price_character
    char = Character(
        user_id=user.id,
        name=body.name,
        description=body.description,
        style_keywords=body.style_keywords,
    )
    db.add(char)
    await db.commit()
    await db.refresh(char)
    return char


@router.post("/{id}/image", response_model=CharacterOut)
async def upload_character_image(
    id: int,
    file: UploadFile,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Character).where(Character.id == id, Character.user_id == user.id)
    )
    char = result.scalar_one_or_none()
    if char is None:
        raise HTTPException(404, "Character not found")

    save_dir = settings.media_dir / "characters"
    save_dir.mkdir(parents=True, exist_ok=True)
    dest = save_dir / f"{id}.jpg"
    dest.write_bytes(await file.read())

    char.image_url = f"/media/characters/{id}.jpg"
    await db.commit()
    await db.refresh(char)
    return char


@router.delete("/{id}", status_code=204)
async def delete_character(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Character).where(
            Character.id == id,
            Character.user_id == user.id,
            Character.is_default.is_(False),
        )
    )
    char = result.scalar_one_or_none()
    if char is None:
        raise HTTPException(404, "Character not found or is a default character")

    await db.delete(char)
    await db.commit()
