"""Video generation service using Google Veo via the Gemini API.

Supports optional reference images for style/character consistency.
Limits concurrency to avoid 429 rate-limit errors.
"""

from __future__ import annotations

import asyncio
import logging
import time
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import httpx
from google.cloud import storage as gcs_storage
from google.genai import types
from google.genai.errors import ClientError
from PIL import Image, ImageFile, ImageOps

# Some uploads are truncated; still try to decode.
ImageFile.LOAD_TRUNCATED_IMAGES = True

from backend.app.config import settings
from backend.app.services.genai_client import make_client

logger = logging.getLogger(__name__)

_MAX_CONCURRENT = 2
_MAX_RETRIES = 3
_RETRY_BASE_DELAY = 30

_semaphore: asyncio.Semaphore | None = None


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        _semaphore = asyncio.Semaphore(_MAX_CONCURRENT)
    return _semaphore


# Veo is picky about reference images: wrong MIME, EXIF orientation, or huge PNGs
# can yield "Failed to get the dimensions of the image."
_MAX_REF_SIDE = 2048
_MIN_REF_SIDE = 256


def _prepare_reference_image(path: Path) -> tuple[bytes, str] | None:
    """Decode, apply EXIF orientation, resize if needed, re-encode as JPEG.

    Returns None if the file is missing, empty, or not a decodable image (caller
    may still run text-only Veo).
    """
    if not path.is_file():
        logger.warning("Veo reference: not a file: %s", path)
        return None
    raw = path.read_bytes()
    if len(raw) < 32:
        logger.warning("Veo reference: file too small (%d B): %s", len(raw), path)
        return None

    try:
        im = Image.open(BytesIO(raw))
        im.load()
    except Image.UnidentifiedImageError:
        logger.warning(
            "Veo reference: cannot decode image (re-upload character photo): %s",
            path,
        )
        return None
    except OSError as e:
        logger.warning("Veo reference: read error for %s: %s", path, e)
        return None

    try:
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

        w, h = im.size
        longest = max(w, h)
        shortest = min(w, h)
        if longest > _MAX_REF_SIDE:
            scale = _MAX_REF_SIDE / longest
            im = im.resize(
                (max(1, int(w * scale)), max(1, int(h * scale))),
                Image.Resampling.LANCZOS,
            )
        elif shortest < _MIN_REF_SIDE and shortest > 0:
            scale = _MIN_REF_SIDE / shortest
            im = im.resize(
                (max(1, int(w * scale)), max(1, int(h * scale))),
                Image.Resampling.LANCZOS,
            )

        buf = BytesIO()
        im.save(buf, format="JPEG", quality=92, optimize=True)
        data = buf.getvalue()
        w, h = im.size
        logger.info(
            "Veo reference image prepared: %s → %d×%d JPEG, %d bytes",
            path.name,
            w,
            h,
            len(data),
        )
        return data, "image/jpeg"
    finally:
        im.close()


def _download_gs_uri(uri: str, dest: Path) -> None:
    """Download an object from gs://bucket/path using ADC (service account)."""
    if not uri.startswith("gs://"):
        raise ValueError(f"Not a GCS URI: {uri!r}")
    rest = uri[5:]
    slash = rest.index("/")
    bucket_name, blob_path = rest[:slash], rest[slash + 1 :]
    client = gcs_storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    blob.download_to_filename(str(dest))


def _persist_veo_video(video: types.Video, dest: Path) -> None:
    """Save Veo output to disk. Vertex does not support client.files.download()."""
    if video.video_bytes:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(video.video_bytes)
        return
    uri = video.uri
    if not uri:
        raise RuntimeError("Veo returned a video with neither bytes nor uri")
    if uri.startswith("gs://"):
        _download_gs_uri(uri, dest)
        return
    if uri.startswith("http://") or uri.startswith("https://"):
        dest.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=600.0) as http:
            r = http.get(uri, follow_redirects=True)
            r.raise_for_status()
            dest.write_bytes(r.content)
        return
    raise RuntimeError(f"Unsupported video uri scheme: {uri!r}")


def _generate_video_sync(
    prompt: str,
    index: int,
    reference_images: list[types.Image] | None = None,
) -> Path:
    """Blocking call: generate one video clip and save it to disk, with retries."""
    client = make_client()

    config_kwargs: dict = {
        "aspect_ratio": "16:9",
        "resolution": settings.veo_resolution,
    }
    # Veo rejects multiple reference images with STYLE ("mix of references").
    # Use a single ASSET reference for character consistency.
    if reference_images:
        if len(reference_images) > 1:
            logger.info(
                "Veo: using only the first of %d reference images (API limit)",
                len(reference_images),
            )
        ref = reference_images[0]
        config_kwargs["reference_images"] = [
            types.VideoGenerationReferenceImage(
                image=ref,
                reference_type=types.VideoGenerationReferenceType.ASSET,
            )
        ]

    generate_kwargs: dict = {
        "model": settings.veo_model,
        "prompt": prompt,
        "config": types.GenerateVideosConfig(**config_kwargs),
    }

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            logger.info(
                "Veo: submitting scene %d (attempt %d/%d)…",
                index, attempt, _MAX_RETRIES,
            )
            operation = client.models.generate_videos(**generate_kwargs)

            while not operation.done:
                time.sleep(10)
                operation = client.operations.get(operation)

            if operation.error:
                raise RuntimeError(
                    f"Veo operation failed: {operation.error!r}"
                )
            # Vertex LRO populates `result`; mldev may use `response` (SDK docs use `result`).
            videos_resp = operation.result or operation.response
            if not videos_resp or not videos_resp.generated_videos:
                raise RuntimeError(
                    "Veo returned no videos (check safety filters / policy). "
                    f"rai_media_filtered_reasons={getattr(videos_resp, 'rai_media_filtered_reasons', None)}"
                )
            generated_video = videos_resp.generated_videos[0]
            settings.tmp_dir.mkdir(parents=True, exist_ok=True)
            dest = settings.tmp_dir / f"scene_{index}_{uuid4().hex[:6]}.mp4"
            _persist_veo_video(generated_video.video, dest)
            logger.info("Veo: scene %d saved (%d bytes)", index, dest.stat().st_size)
            return dest

        except ClientError as e:
            if "429" in str(e) and attempt < _MAX_RETRIES:
                delay = _RETRY_BASE_DELAY * attempt
                logger.warning(
                    "Veo: scene %d rate-limited, retrying in %ds…", index, delay
                )
                time.sleep(delay)
            else:
                raise

    raise RuntimeError(f"Scene {index} failed after {_MAX_RETRIES} attempts")


async def generate_video(
    prompt: str,
    reference_image_paths: list[Path] | None = None,
) -> Path:
    """Generate a single video clip, optionally using reference images.

    Returns the path to the saved mp4 file.
    """
    ref_images: list[types.Image] | None = None
    if reference_image_paths:
        p = reference_image_paths[0]
        prepared = _prepare_reference_image(p)
        if prepared:
            img_bytes, mime = prepared
            ref_images = [types.Image(image_bytes=img_bytes, mime_type=mime)]
        else:
            logger.warning(
                "Veo: reference image unusable, generating from text prompt only (%s)",
                p,
            )

    sem = _get_semaphore()
    async with sem:
        return await asyncio.to_thread(
            _generate_video_sync, prompt, 0, ref_images
        )
