import json
import shutil
import asyncio
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from google.genai import types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import async_session, get_db
from backend.app.models import (
    Asset,
    AssetType,
    Character,
    Script,
    User,
    VideoGenerationJob,
    VideoJobStatus,
)
from backend.app.schemas import (
    AssetOut,
    VideoGenerateFromScriptRequest,
    VideoGenerateRequest,
    VideoJobOut,
)
from backend.app.services.video_gen import generate_video
from backend.app.services.genai_client import make_client

router = APIRouter()

_DIALOGUE_INLINE_RE = re.compile(r'(?i)\b(says)\s*:\s*["“].*?["”]')
_CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
_DEHUMANIZING_RE = re.compile(r"(?i)\b(rat-?like|vermin|subhuman)\b")


def _sanitize_scene_description_for_veo(text: str) -> str:
    """
    Veo moderation is sensitive to quoted dialogue (especially in Cyrillic).
    The script model may include lines like: `X says: "..."`.
    We strip those to avoid prompt rejection, keeping visuals intact.
    """
    t = (text or "").strip()
    if not t:
        return t
    # Remove inline dialogue blocks like: `Prostakov says: "..."`.
    t = _DIALOGUE_INLINE_RE.sub("", t)
    # Remove any remaining quoted substrings (conservative).
    t = re.sub(r'["“][^"”]{1,300}["”]', "", t)
    # Drop Cyrillic-only fragments to reduce moderation hits.
    t = _CYRILLIC_RE.sub("", t)
    # Remove dehumanizing / animal-comparison terms that often trigger moderation.
    t = _DEHUMANIZING_RE.sub("", t)
    # Remove a small set of high-risk keywords (best-effort).
    t = re.sub(
        r"(?i)\b(nude|nudity|sex|sexual|porn|explicit|rape|drugs?|cocaine|heroin|meth|weapon|gun|knife|blood|gore|suicide|kill|murder)\b",
        "",
        t,
    )
    # Clean whitespace/punctuation artifacts.
    t = re.sub(r"\s{2,}", " ", t).strip()
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    return t


def _scene_video_title(script_title: str, scene_num: int, total_scenes: int) -> str:
    base = script_title.strip() or "Video"
    # Keep it short for UI lists.
    if len(base) > 42:
        base = base[:41].rstrip() + "…"
    return f"{scene_num}/{total_scenes} · {base}"


async def _neutralize_character_identity_block(identity_block: str) -> str:
    """
    Always rewrite character identity to a neutral, policy-safe English block.
    This avoids Veo moderation triggers from negative traits or dehumanizing words.
    """
    raw = (identity_block or "").strip()
    if not raw:
        return "Character identity block:\n(no explicit character identities provided)"

    # Fast local cleanup before asking Gemini.
    cleaned = _sanitize_scene_description_for_veo(raw)
    if not cleaned:
        cleaned = raw

    system = (
        "You rewrite character identity blocks for a video generation model.\n"
        "Rewrite into neutral, respectful, policy-safe English.\n"
        "Rules:\n"
        "- Remove insults, harassment, hate, dehumanizing comparisons (no animal/vermin metaphors).\n"
        "- Remove personality judgments like 'vindictive', 'cunning', 'rat-like', etc.\n"
        "- Keep only visual identity useful for consistency: age range, face/hair, body type, outfit, colors, accessories, vibe, posture.\n"
        "- No dialogue.\n"
        "- Output must be English.\n"
        "- Keep it concise (max 900 characters).\n"
        "Return ONLY the rewritten identity block text."
    )

    try:
        client = make_client()
        resp = await client.aio.models.generate_content(
            model=settings.gemini_model,
            contents=f"IDENTITY BLOCK:\n{cleaned}",
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0.1,
                max_output_tokens=600,
            ),
        )
        text = (getattr(resp, "text", None) or "").strip()
        if text:
            if (text.startswith('"') and text.endswith('"')) or (
                text.startswith("“") and text.endswith("”")
            ):
                text = text[1:-1].strip()
            return text[:900]
    except Exception:
        # If rewriting fails, fall back to the cleaned local version.
        pass

    return cleaned[:900]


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
    # file_url looks like: /media/video/{id}.mp4
    relative = file_url.lstrip("/").removeprefix("media/")
    return settings.media_dir / relative


def _scene_prompt_with_continuity(
    scene_description: str,
    scene_num: int,
    total_scenes: int,
    prev_scene_summary: str | None,
    scene_characters: list[str] | None,
    main_character_name: str | None,
    character_identity_block: str,
) -> str:
    continuity = (
        "Continuity requirements:\n"
        "- Keep character identity, wardrobe, and proportions consistent.\n"
        "- Preserve location/time continuity unless explicitly changed.\n"
        "- Dialogue tone should continue naturally from previous scene.\n"
    )
    prev = (
        f"Previous scene summary:\n{prev_scene_summary}\n"
        if prev_scene_summary
        else "Previous scene summary:\n(none; opening scene)\n"
    )
    chars_block = (
        "Characters required in this scene (from script):\n"
        + (
            "\n".join(f"- {c}" for c in scene_characters)
            if scene_characters
            else "(none; opening scene or no explicit characters)"
        )
        + "\n\n"
    )
    main_block = (
        f"Main character (photo reference): {main_character_name}\n\n"
        if main_character_name
        else ""
    )

    return (
        f"You are generating Scene {scene_num}/{total_scenes} for a music-video sequence.\n\n"
        f"{main_block}"
        f"{character_identity_block}\n"
        f"{chars_block}"
        f"{prev}\n"
        f"{continuity}\n"
        f"Current scene description:\n{scene_description}"
    )


async def _resolve_identity_and_references(
    db: AsyncSession,
    character_ids: list[int],
) -> tuple[list[Path], str, str | None]:
    """
    Returns:
      - ref_paths: only the main character photo (Veo uses only 1 reference image)
      - identity_block: identity lines for all selected characters
      - main_character_name: name of the first selected character
    """
    if not character_ids:
        return [], "Character identity block:\n(no explicit character identities provided)", None

    result = await db.execute(select(Character).where(Character.id.in_(character_ids)))
    by_id = {c.id: c for c in result.scalars().all()}
    ordered_chars = [by_id[i] for i in character_ids if i in by_id]

    main_character_name = ordered_chars[0].name if ordered_chars else None

    ref_paths: list[Path] = []
    identity_lines: list[str] = []
    for idx, ch in enumerate(ordered_chars):
        tag = " (MAIN PHOTO)" if idx == 0 else ""
        identity_lines.append(
            f"- {ch.name}{tag}: {ch.description}. Visual keywords: {ch.style_keywords}."
        )
        # Veo reference: only first one.
        if idx == 0 and ch.image_url:
            file_path = settings.media_dir / ch.image_url.lstrip("/").removeprefix("media/")
            if file_path.exists():
                ref_paths.append(file_path)

    identity_block = "Character identity block:\n" + "\n".join(identity_lines)
    neutral_identity_block = await _neutralize_character_identity_block(identity_block)
    return ref_paths, neutral_identity_block, main_character_name


def _save_video_asset(
    db: AsyncSession,
    user_id: int,
    script_id: int | None,
    title: str,
) -> Asset:
    asset = Asset(
        user_id=user_id,
        type=AssetType.VIDEO,
        title=title,
        script_id=script_id,
        file_url="",
    )
    db.add(asset)
    return asset


def _select_scene_indices(
    scenes_count: int,
    scene_indices: list[int],
    scene_count: int | None,
) -> list[int]:
    if scene_indices:
        selected = sorted(set(scene_indices))
    elif scene_count is not None:
        selected = list(range(min(scene_count, scenes_count)))
    else:
        selected = list(range(scenes_count))
    return selected


def _job_to_out(job: VideoGenerationJob) -> VideoJobOut:
    return VideoJobOut(
        id=job.id,
        script_id=job.script_id,
        status=job.status.value,
        total_scenes=job.total_scenes,
        completed_scenes=job.completed_scenes,
        asset_ids=json.loads(job.asset_ids_json or "[]"),
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


async def _run_generate_from_script_job(
    job_id: int,
    user_id: int,
    script_id: int,
    selected_indices: list[int],
    character_ids: list[int],
) -> None:
    async with async_session() as db:
        job = await db.get(VideoGenerationJob, job_id)
        if not job:
            return
        job.status = VideoJobStatus.RUNNING
        await db.commit()

        script_result = await db.execute(
            select(Script).where(Script.id == script_id, Script.user_id == user_id)
        )
        script = script_result.scalar_one_or_none()
        if script is None:
            job.status = VideoJobStatus.FAILED
            job.error_message = "Script not found"
            await db.commit()
            return

        scenes = json.loads(script.scenes_json)
        ref_paths, identity_block, main_character_name = await _resolve_identity_and_references(
            db=db, character_ids=character_ids
        )

        created_ids: list[int] = []
        prev_summary: str | None = None
        try:
            for i in selected_indices:
                scene = scenes[i]
                scene_desc = _sanitize_scene_description_for_veo(scene.get("description", ""))
                scene_characters = scene.get("characters") or []
                prompt = _scene_prompt_with_continuity(
                    scene_description=scene_desc,
                    scene_num=i + 1,
                    total_scenes=len(scenes),
                    prev_scene_summary=prev_summary,
                    scene_characters=scene_characters,
                    main_character_name=main_character_name,
                    character_identity_block=identity_block,
                )
                tmp_path = await generate_video(prompt, ref_paths or None)

                asset = _save_video_asset(
                    db=db,
                    user_id=user_id,
                    script_id=script.id,
                    title=_scene_video_title(script.title, i + 1, len(scenes)),
                )
                await db.flush()
                video_dir = settings.media_dir / "video"
                video_dir.mkdir(parents=True, exist_ok=True)
                dest = video_dir / f"{asset.id}.mp4"
                shutil.move(str(tmp_path), str(dest))
                asset.file_url = f"/media/video/{asset.id}.mp4"
                created_ids.append(asset.id)
                prev_summary = scene_desc[:700]

                job.completed_scenes = len(created_ids)
                job.asset_ids_json = json.dumps(created_ids)
                await db.commit()

            user = await db.get(User, user_id)
            if user:
                user.balance -= settings.price_video * len(selected_indices)
            job.status = VideoJobStatus.DONE
            await db.commit()
        except Exception as e:
            job.status = VideoJobStatus.FAILED
            job.error_message = str(e)[:2000]
            await db.commit()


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


@router.post("/generate-from-script", response_model=list[AssetOut], status_code=201)
async def generate_from_script(
    body: VideoGenerateFromScriptRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    script_result = await db.execute(
        select(Script).where(Script.id == body.script_id, Script.user_id == user.id)
    )
    script = script_result.scalar_one_or_none()
    if script is None:
        raise HTTPException(404, "Script not found")

    scenes = json.loads(script.scenes_json)
    if not scenes:
        raise HTTPException(400, "Script has no scenes")

    selected_indices = _select_scene_indices(
        scenes_count=len(scenes),
        scene_indices=body.scene_indices,
        scene_count=body.scene_count,
    )
    if not selected_indices:
        raise HTTPException(400, "No scenes selected for generation")

    invalid = [i for i in selected_indices if i < 0 or i >= len(scenes)]
    if invalid:
        raise HTTPException(400, f"Invalid scene indices: {invalid}")

    total_price = settings.price_video * len(selected_indices)
    _check_balance(user, total_price)

    ref_paths, identity_block, main_character_name = await _resolve_identity_and_references(
        db=db, character_ids=body.character_ids
    )

    created: list[Asset] = []
    prev_summary: str | None = None
    for i in selected_indices:
        scene = scenes[i]
        scene_desc = _sanitize_scene_description_for_veo(scene.get("description", ""))
        scene_characters = scene.get("characters") or []
        prompt = _scene_prompt_with_continuity(
            scene_description=scene_desc,
            scene_num=i + 1,
            total_scenes=len(scenes),
            prev_scene_summary=prev_summary,
            scene_characters=scene_characters,
            main_character_name=main_character_name,
            character_identity_block=identity_block,
        )
        tmp_path = await generate_video(prompt, ref_paths or None)

        asset = _save_video_asset(
            db=db,
            user_id=user.id,
            script_id=script.id,
            title=_scene_video_title(script.title, i + 1, len(scenes)),
        )
        await db.flush()
        video_dir = settings.media_dir / "video"
        video_dir.mkdir(parents=True, exist_ok=True)
        dest = video_dir / f"{asset.id}.mp4"
        shutil.move(str(tmp_path), str(dest))
        asset.file_url = f"/media/video/{asset.id}.mp4"
        created.append(asset)
        prev_summary = scene_desc[:700]

    user.balance -= total_price
    await db.commit()
    for a in created:
        await db.refresh(a)
    return created


@router.post("/generate-from-script/async", response_model=VideoJobOut, status_code=202)
async def generate_from_script_async(
    body: VideoGenerateFromScriptRequest,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    script_result = await db.execute(
        select(Script).where(Script.id == body.script_id, Script.user_id == user.id)
    )
    script = script_result.scalar_one_or_none()
    if script is None:
        raise HTTPException(404, "Script not found")
    scenes = json.loads(script.scenes_json)
    if not scenes:
        raise HTTPException(400, "Script has no scenes")

    selected_indices = _select_scene_indices(
        scenes_count=len(scenes),
        scene_indices=body.scene_indices,
        scene_count=body.scene_count,
    )
    if not selected_indices:
        raise HTTPException(400, "No scenes selected for generation")
    invalid = [i for i in selected_indices if i < 0 or i >= len(scenes)]
    if invalid:
        raise HTTPException(400, f"Invalid scene indices: {invalid}")

    total_price = settings.price_video * len(selected_indices)
    _check_balance(user, total_price)

    job = VideoGenerationJob(
        user_id=user.id,
        script_id=script.id,
        status=VideoJobStatus.QUEUED,
        total_scenes=len(selected_indices),
        completed_scenes=0,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    asyncio.create_task(
        _run_generate_from_script_job(
            job_id=job.id,
            user_id=user.id,
            script_id=script.id,
            selected_indices=selected_indices,
            character_ids=body.character_ids,
        )
    )
    return _job_to_out(job)


@router.get("/jobs/{job_id}", response_model=VideoJobOut)
async def get_video_job(
    job_id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(VideoGenerationJob).where(
            VideoGenerationJob.id == job_id,
            VideoGenerationJob.user_id == user.id,
        )
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise HTTPException(404, "Job not found")
    return _job_to_out(job)


@router.delete("/{id}", status_code=204)
async def delete_video(
    id: int,
    user_data: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user(user_data["id"], db)
    result = await db.execute(
        select(Asset).where(Asset.id == id, Asset.user_id == user.id, Asset.type == AssetType.VIDEO)
    )
    asset = result.scalar_one_or_none()
    if asset is None:
        raise HTTPException(404, "Video not found")

    try:
        file_path = _resolve_asset_file_path(asset.file_url)
        if file_path.exists():
            file_path.unlink()
    except Exception:
        # If file deletion fails, still delete DB record.
        pass

    await db.delete(asset)
    await db.commit()
