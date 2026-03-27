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
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
        str(dst),
    )


async def _try_fast_concat(video_paths: list[Path], concat_video: Path) -> bool:
    """Try stream-copy concat first. Returns True on success."""
    fast_concat_list = settings.tmp_dir / f"concat_fast_{uuid4().hex[:8]}.txt"
    fast_concat_list.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in video_paths),
        encoding="utf-8",
    )
    try:
        await _run_ffmpeg(
            "-f", "concat", "-safe", "0",
            "-i", str(fast_concat_list),
            "-c", "copy",
            str(concat_video),
        )
        return True
    except Exception as e:
        logger.info("Fast concat fallback to normalize path: %s", e)
        return False
    finally:
        try:
            fast_concat_list.unlink(missing_ok=True)
        except Exception:
            pass


async def assemble_clip(video_paths: list[Path], audio_path: Path | None) -> Path:
    """Concatenate video scenes and overlay the music track.

    Returns the path to the final MP4 file.
    """
    settings.tmp_dir.mkdir(parents=True, exist_ok=True)
    uid = uuid4().hex[:8]

    concat_video = settings.tmp_dir / f"concat_video_{uid}.mp4"
    used_fast_concat = await _try_fast_concat(video_paths, concat_video)
    normalized: list[Path] = []

    if not used_fast_concat:
        for i, vp in enumerate(video_paths):
            norm = settings.tmp_dir / f"norm_{uid}_{i}.mp4"
            await _normalize_clip(vp, norm)
            normalized.append(norm)

        concat_list = settings.tmp_dir / f"concat_{uid}.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.resolve()}'" for p in normalized),
            encoding="utf-8",
        )
        try:
            await _run_ffmpeg(
                "-f", "concat", "-safe", "0",
                "-i", str(concat_list),
                "-c", "copy",
                str(concat_video),
            )
        finally:
            try:
                concat_list.unlink(missing_ok=True)
            except Exception:
                pass

    final = settings.tmp_dir / f"clip_{uid}.mp4"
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
        prepared_audio = settings.tmp_dir / f"audio_prepared_{uid}.aac"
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

    # Cleanup temp files from this request.
    try:
        concat_video.unlink(missing_ok=True)
        for p in normalized:
            p.unlink(missing_ok=True)
        if audio_path is not None:
            (settings.tmp_dir / f"audio_prepared_{uid}.aac").unlink(missing_ok=True)
    except Exception:
        pass

    logger.info("Final clip assembled: %s (%d bytes)", final, final.stat().st_size)
    return final
