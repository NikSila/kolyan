"""FFmpeg-based assembler: concatenate scene clips and overlay the music track."""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from uuid import uuid4

from backend.app.config import settings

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


async def _run_ffprobe(*args: str) -> str:
    cmd = ["ffprobe", *args]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed (rc={proc.returncode}): {err.decode()[-500:]}")
    return out.decode().strip()


async def _get_duration_seconds(path: Path) -> float:
    out = await _run_ffprobe(
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    )
    try:
        return max(0.0, float(out))
    except Exception:
        return 0.0


async def _normalize_clip(src: Path, dst: Path) -> None:
    """Re-encode clip to uniform video+audio for safe concatenation."""
    await _run_ffmpeg(
        "-i", str(src),
        "-vf", "scale=1280:720:force_original_aspect_ratio=decrease,"
               "pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        str(dst),
    )


async def assemble_clip(video_paths: list[Path], audio_path: Path | None) -> Path:
    """Concatenate video scenes and overlay the music track.

    Returns the path to the final MP4 file.
    """
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)

    normalized: list[Path] = []
    for i, vp in enumerate(video_paths):
        norm = settings.tmp_dir / f"norm_{i}.mp4"
        await _normalize_clip(vp, norm)
        normalized.append(norm)

    concat_list = settings.tmp_dir / "concat.txt"
    concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in normalized),
        encoding="utf-8",
    )

    concat_video = settings.tmp_dir / "concat_video.mp4"
    await _run_ffmpeg(
        "-f", "concat", "-safe", "0",
        "-i", str(concat_list),
        "-c", "copy",
        str(concat_video),
    )

    final = settings.tmp_dir / f"clip_{uuid4().hex[:8]}.mp4"
    if audio_path is None:
        # Keep original dialogue/audio from video scenes.
        await _run_ffmpeg(
            "-i", str(concat_video),
            "-c", "copy",
            "-movflags", "+faststart",
            str(final),
        )
    else:
        # Make external music match video duration: loop if too short, trim if too long.
        video_dur = await _get_duration_seconds(concat_video)
        prepared_audio = settings.tmp_dir / "audio_prepared.aac"
        audio_input = audio_path
        if video_dur > 0.2:
            await _run_ffmpeg(
                "-stream_loop", "-1",
                "-i", str(audio_path),
                "-t", f"{video_dur:.3f}",
                "-c:a", "aac", "-b:a", "192k",
                str(prepared_audio),
            )
            audio_input = prepared_audio

        await _run_ffmpeg(
            "-i", str(concat_video),
            "-i", str(audio_input),
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v:0", "-map", "1:a:0",
            "-movflags", "+faststart",
            str(final),
        )

    logger.info("Final clip assembled: %s (%d bytes)", final, final.stat().st_size)
    return final
