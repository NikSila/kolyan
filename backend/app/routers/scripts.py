import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Asset, Script, User, VideoGenerationJob, Character
from backend.app.schemas import (
    SceneOut,
    ScriptGenerateRequest,
    ScriptOut,
    ScriptUpdateRequest,
)
from backend.app.services.kolyan_agent import generate_script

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


def _script_to_out(script: Script) -> ScriptOut:
    scenes = [SceneOut(**s) for s in json.loads(script.scenes_json)]
    return ScriptOut(
        id=script.id,
        title=script.title,
        music_prompt=script.music_prompt,
        lyrics=script.lyrics,
        scenes=scenes,
        style=script.style,
        language=script.language,
        created_at=script.created_at,
    )


@router.get("/", response_model=list[ScriptOut])
async def list_scripts(
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(select(Script).where(Script.user_id == user.id))
    return [_script_to_out(s) for s in result.scalars().all()]


@router.get("/{id}", response_model=ScriptOut)
async def get_script(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Script).where(Script.id == id, Script.user_id == user.id)
    )
    script = result.scalar_one_or_none()
    if script is None:
        raise HTTPException(404, "Script not found")
    return _script_to_out(script)


@router.post("/generate", response_model=ScriptOut, status_code=201)
async def generate(
    body: ScriptGenerateRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    _check_balance(user, settings.price_script)

    char_descriptions: list[str] = []
    if body.character_ids:
        result = await db.execute(
            select(Character).where(Character.id.in_(body.character_ids))
        )
        for ch in result.scalars().all():
            char_descriptions.append(f"{ch.name}: {ch.description} ({ch.style_keywords})")

    generated = await generate_script(
        body.prompt,
        body.style,
        body.language,
        body.scene_count,
        char_descriptions,
    )

    user.balance -= settings.price_script
    script = Script(
        user_id=user.id,
        title=generated["title"],
        music_prompt=generated["music_prompt"],
        lyrics=generated["lyrics"],
        scenes_json=json.dumps(generated["scenes"], ensure_ascii=False),
        style=body.style,
        language=body.language,
    )
    db.add(script)
    await db.commit()
    await db.refresh(script)
    return _script_to_out(script)


@router.delete("/{id}", status_code=204)
async def delete_script(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Script).where(Script.id == id, Script.user_id == user.id)
    )
    script = result.scalar_one_or_none()
    if script is None:
        raise HTTPException(404, "Script not found")

    # Detach assets that reference this script (keep generated media, only unlink).
    assets_result = await db.execute(
        select(Asset).where(Asset.user_id == user.id, Asset.script_id == script.id)
    )
    for asset in assets_result.scalars().all():
        asset.script_id = None

    # Remove background generation jobs for this script.
    jobs_result = await db.execute(
        select(VideoGenerationJob).where(
            VideoGenerationJob.user_id == user.id,
            VideoGenerationJob.script_id == script.id,
        )
    )
    for job in jobs_result.scalars().all():
        await db.delete(job)

    await db.delete(script)
    await db.commit()


@router.patch("/{id}", response_model=ScriptOut)
async def update_script(
    id: int,
    body: ScriptUpdateRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Script).where(Script.id == id, Script.user_id == user.id)
    )
    script = result.scalar_one_or_none()
    if script is None:
        raise HTTPException(404, "Script not found")

    if body.title is not None:
        script.title = body.title
    if body.music_prompt is not None:
        script.music_prompt = body.music_prompt
    if body.lyrics is not None:
        script.lyrics = body.lyrics
    if body.style is not None:
        script.style = body.style
    if body.language is not None:
        script.language = body.language
    if body.scenes is not None:
        script.scenes_json = json.dumps(
            [scene.model_dump() for scene in body.scenes],
            ensure_ascii=False,
        )

    await db.commit()
    await db.refresh(script)
    return _script_to_out(script)
