"""Video generation service using Google Veo 3.1 via the Gemini API.

Uses the native generate_videos endpoint — same API key as Gemini/Lyria.
Limits concurrency to avoid 429 rate-limit errors.
"""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from uuid import uuid4

from google import genai
from google.genai import types
from google.genai.errors import ClientError

from bot.config import settings
from bot.models.script import Scene
from bot.services.characters import enrich_scene_prompt

logger = logging.getLogger(__name__)

_MAX_CONCURRENT = 2
_MAX_RETRIES = 3
_RETRY_BASE_DELAY = 30


def _generate_scene_sync(prompt: str, index: int) -> Path:
    """Blocking call: generate one video clip and save it to disk, with retries."""
    client = genai.Client(vertexai=True, api_key=settings.vertex_api_key)

    for attempt in range(1, _MAX_RETRIES + 1):
        try:
            logger.info(
                "Veo 3.1: submitting scene %d (attempt %d/%d)…",
                index, attempt, _MAX_RETRIES,
            )
            operation = client.models.generate_videos(
                model=settings.veo_model,
                prompt=prompt,
                config=types.GenerateVideosConfig(
                    aspect_ratio="16:9",
                    resolution=settings.veo_resolution,
                ),
            )

            while not operation.done:
                time.sleep(10)
                operation = client.operations.get(operation)

            generated_video = operation.response.generated_videos[0]
            client.files.download(file=generated_video.video)

            dest = settings.tmp_dir / f"scene_{index}_{uuid4().hex[:6]}.mp4"
            generated_video.video.save(str(dest))
            logger.info("Veo 3.1: scene %d saved (%d bytes)", index, dest.stat().st_size)
            return dest

        except ClientError as e:
            if "429" in str(e) and attempt < _MAX_RETRIES:
                delay = _RETRY_BASE_DELAY * attempt
                logger.warning(
                    "Veo 3.1: scene %d rate-limited, retrying in %ds…", index, delay
                )
                time.sleep(delay)
            else:
                raise

    raise RuntimeError(f"Scene {index} failed after {_MAX_RETRIES} attempts")


async def generate_scene_video(
    scene: Scene, index: int, semaphore: asyncio.Semaphore
) -> Path:
    """Generate a single video clip for one scene (async wrapper with concurrency limit)."""
    async with semaphore:
        prompt = enrich_scene_prompt(scene.description, scene.characters)
        return await asyncio.to_thread(_generate_scene_sync, prompt, index)


async def generate_all_scenes(scenes: list[Scene]) -> list[Path]:
    """Generate video clips for all scenes with limited concurrency."""
    sem = asyncio.Semaphore(_MAX_CONCURRENT)
    tasks = [generate_scene_video(scene, i, sem) for i, scene in enumerate(scenes)]
    return list(await asyncio.gather(*tasks))
