"""FFmpeg-based assembler: concatenate scene clips and overlay the music track."""

from __future__ import annotations

import asyncio
import logging
import tempfile
from pathlib import Path
from uuid import uuid4

from bot.config import settings

logger = logging.getLogger(__name__)


async def _run_ffmpeg(*args: str) -> None:
    cmd = ["ffmpeg", "-y", *args]
    logger.info("Running: %s", " ".join(cmd))
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed (rc={proc.returncode}): {stderr.decode()[-500:]}")


async def _normalize_clip(src: Path, dst: Path) -> None:
    """Re-encode a clip to uniform codec/resolution/fps for safe concatenation."""
    await _run_ffmpeg(
        "-i", str(src),
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,"
               "pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-an",
        str(dst),
    )


async def assemble_clip(video_paths: list[Path], audio_path: Path) -> Path:
    """Concatenate video scenes and overlay the music track.

    Returns the path to the final MP4 file.
    """
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)

    # 1. Normalize all clips to the same format
    normalized: list[Path] = []
    for i, vp in enumerate(video_paths):
        norm = settings.tmp_dir / f"norm_{i}.mp4"
        await _normalize_clip(vp, norm)
        normalized.append(norm)

    # 2. Build concat list file
    concat_list = settings.tmp_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in normalized),
        encoding="utf-8",
    )

    # 3. Concatenate video clips
    concat_video = settings.tmp_dir / "concat_video.mp4"
    await _run_ffmpeg(
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        str(concat_video),
    )

    # 4. Overlay music — use shortest of video/audio
    final = settings.tmp_dir / f"clip_{uuid4().hex[:8]}.mp4"
    await _run_ffmpeg(
        "-i", str(concat_video),
        "-i", str(audio_path),
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-map", "0:v:0", "-map", "1:a:0",
        "-shortest",
        "-movflags", "+faststart",
        str(final),
    )

    logger.info("Final clip assembled: %s (%d bytes)", final, final.stat().st_size)
    return final
