import json
import mimetypes
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from google.genai import types
from google.genai.errors import ClientError
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from PIL import Image, ImageFile, ImageOps

from backend.app.auth import get_current_user
from backend.app.config import settings
from backend.app.db import get_db
from backend.app.models import Character, User
from backend.app.schemas import CharacterCreate, CharacterOut, CharacterUpdateRequest
from backend.app.services.genai_client import make_client

router = APIRouter()

# Some uploads are truncated; still try to decode and normalize.
ImageFile.LOAD_TRUNCATED_IMAGES = True


def _decode_and_normalize_to_jpeg(raw: bytes) -> bytes:
    """Decode image bytes and re-encode as JPEG (improves Veo reference parsing)."""
    im = Image.open(BytesIO(raw))
    try:
        im.load()
        im = ImageOps.exif_transpose(im)

        if im.mode in ("RGBA", "LA"):
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        elif im.mode == "P":
            if "transparency" in im.info:
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
        elif im.mode != "RGB":
            im = im.convert("RGB")

        buf = BytesIO()
        im.save(buf, format="JPEG", quality=92, optimize=True)
        return buf.getvalue()
    finally:
        im.close()


def _skip_to_next_model(err: ClientError) -> bool:
    """Retry with another model: access/not-found/unsupported request for this model."""
    s = str(err)
    return any(
        x in s
        for x in (
            "NOT_FOUND",
            "does not have access",
            "INVALID_ARGUMENT",
            "not supported",
            "was not found",
        )
    )


async def _generate_with_best_vision_model(
    *,
    client,
    contents,
    config: types.GenerateContentConfig,
) -> object:
    """
    Photo understanding: image + text -> text/JSON.

    Use multimodal *text* models (e.g. gemini-2.5-flash). Do NOT use *-image* / image-generation
    models here — they return INVALID_ARGUMENT for vision+JSON describe requests.
    """
    model_candidates = [
        settings.gemini_model,
        "gemini-2.5-flash",
        "gemini-2.0-flash-001",
        "gemini-2.0-flash",
    ]

    seen: set[str] = set()
    last_error: Exception | None = None
    for model in model_candidates:
        if model in seen:
            continue
        seen.add(model)
        try:
            return await client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except ClientError as e:
            last_error = e
            if _skip_to_next_model(e):
                continue
            raise

    raise RuntimeError(
        "No accessible vision model for image description. "
        f"Last error: {last_error}"
    )


async def _generate_with_best_image_model(
    *,
    client,
    contents,
    config: types.GenerateContentConfig,
) -> object:
    """
    Image *generation* (text -> image). Try image-capable publisher models in order.

    Not for photo->description; use _generate_with_best_vision_model for that.
    """
    model_candidates = [
        settings.nano_banana_model,
        "gemini-3.1-flash-image-preview",
        "gemini-2.5-flash-image",
    ]

    seen: set[str] = set()
    last_error: Exception | None = None
    for model in model_candidates:
        if model in seen:
            continue
        seen.add(model)
        try:
            return await client.aio.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except ClientError as e:
            last_error = e
            if _skip_to_next_model(e):
                continue
            raise

    raise RuntimeError(
        "No accessible image generation model found for this project. "
        f"Last error: {last_error}"
    )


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
    raw = await file.read()
    jpeg_bytes = _decode_and_normalize_to_jpeg(raw)
    dest.write_bytes(jpeg_bytes)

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


@router.post("/{id}/describe", response_model=CharacterOut)
async def describe_character(
    id: int,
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
    if not char.image_url:
        raise HTTPException(400, "Character image is required")

    image_path = settings.media_dir / char.image_url.lstrip("/").removeprefix("media/")
    if not image_path.exists():
        raise HTTPException(404, "Character image file not found")

    image_bytes = image_path.read_bytes()
    mime, _ = mimetypes.guess_type(str(image_path))
    mime_type = mime or "image/jpeg"

    schema = types.Schema(
        type=types.Type.OBJECT,
        required=["description", "style_keywords"],
        properties={
            "description": types.Schema(type=types.Type.STRING),
            "style_keywords": types.Schema(type=types.Type.STRING),
        },
    )
    prompt = (
        "Analyze this character photo and generate a very detailed visual identity block "
        "for consistent video generation. Return JSON with:\n"
        "- description: concise but rich visual description (age range, face, hair, body, "
        "outfit, colors, accessories, mood, posture)\n"
        "- style_keywords: comma-separated visual anchor keywords for prompt reuse.\n"
        "Avoid names of public persons. Focus only on visible traits."
    )

    client = make_client()
    try:
        response = await _generate_with_best_vision_model(
            client=client,
            contents=[
                prompt,
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.2,
            ),
        )
    except Exception as e:
        raise HTTPException(503, f"Image description model is unavailable: {e}") from e
    data = json.loads(response.text)
    char.description = data.get("description", char.description or "")
    char.style_keywords = data.get("style_keywords", char.style_keywords or "")
    await db.commit()
    await db.refresh(char)
    return char


@router.patch("/{id}", response_model=CharacterOut)
async def update_character(
    id: int,
    body: CharacterUpdateRequest,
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
    if char.is_default:
        raise HTTPException(400, "Default characters cannot be edited")

    if body.name is not None:
        char.name = body.name
    if body.description is not None:
        char.description = body.description
    if body.style_keywords is not None:
        char.style_keywords = body.style_keywords

    await db.commit()
    await db.refresh(char)
    return char


@router.post("/{id}/image-from-description", response_model=CharacterOut)
async def image_from_description(
    id: int,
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
    if char.is_default:
        raise HTTPException(400, "Default characters cannot be regenerated")

    if not char.description.strip() and not char.style_keywords.strip():
        raise HTTPException(400, "Character description/style_keywords are required")

    prompt = (
        "Generate a single portrait image for the following character identity.\n"
        "Keep facial features, age range, hairstyle, outfit, colors, and accessories consistent.\n"
        "Return ONLY the image.\n\n"
        f"Character name: {char.name}\n"
        f"description: {char.description}\n"
        f"style_keywords: {char.style_keywords}\n"
    )

    client = make_client()
    try:
        response = await _generate_with_best_image_model(
            client=client,
            contents=prompt,
            config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
        )
    except Exception as e:
        raise HTTPException(503, f"Image generation model is unavailable: {e}") from e

    img_bytes: bytes | None = None
    for part in response.candidates[0].content.parts:
        if part.inline_data and part.inline_data.data:
            img_bytes = part.inline_data.data
            break

    if not img_bytes:
        raise HTTPException(503, "Nano Banana Pro returned no image")

    jpeg_bytes = _decode_and_normalize_to_jpeg(img_bytes)
    save_dir = settings.media_dir / "characters"
    save_dir.mkdir(parents=True, exist_ok=True)
    dest = save_dir / f"{id}.jpg"
    dest.write_bytes(jpeg_bytes)

    char.image_url = f"/media/characters/{id}.jpg"
    await db.commit()
    await db.refresh(char)
    return char
