"""Orchestrator: ties script generation, music, video, and assembly together."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Awaitable, Callable

from bot.models.script import Script
from bot.services.kolyan_agent import generate_script
from bot.services.music_gen import generate_music
from bot.services.video_gen import generate_all_scenes
from bot.services.assembler import assemble_clip
from bot.config import settings

logger = logging.getLogger(__name__)

StatusCallback = Callable[[str], Awaitable[None]]


async def run_pipeline(
    user_prompt: str,
    on_status: StatusCallback | None = None,
) -> tuple[Path, Script]:
    """Full clip generation pipeline.

    Returns (path_to_final_mp4, script).
    Calls on_status(message) at each major stage so the bot can relay updates.
    """

    async def _status(msg: str) -> None:
        logger.info(msg)
        if on_status:
            await on_status(msg)

    settings.tmp_dir.mkdir(parents=True, exist_ok=True)

    # --- Stage 1: Script ---
    await _status("Братан, пишу сценарий… ✍️")
    script = await generate_script(user_prompt)
    await _status(
        f"Сценарий готов: «{script.title}» — "
        f"{len(script.scenes)} сцен. Теперь генерю музон и видео…"
    )

    # --- Stage 2: Music + Video in parallel ---
    await _status("Запускаю генерацию музыки и видео параллельно… 🎵🎬")
    music_task = asyncio.create_task(generate_music(script))
    video_task = asyncio.create_task(generate_all_scenes(script.scenes))

    audio_path, video_paths = await asyncio.gather(music_task, video_task)
    await _status("Музыка и видео готовы. Собираю клип… 🔧")

    # --- Stage 3: Assembly ---
    final_path = await assemble_clip(video_paths, audio_path)
    await _status("Клип собран! Отправляю… 🚀")

    # --- Cleanup temp intermediaries (keep final) ---
    for p in video_paths:
        p.unlink(missing_ok=True)
    audio_path.unlink(missing_ok=True)
    for f in settings.tmp_dir.glob("norm_*.mp4"):
        f.unlink(missing_ok=True)
    (settings.tmp_dir / "concat.txt").unlink(missing_ok=True)
    (settings.tmp_dir / "concat_video.mp4").unlink(missing_ok=True)

    return final_path, script
