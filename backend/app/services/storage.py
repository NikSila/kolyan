"""Simple local file storage service."""

from __future__ import annotations

import logging
from pathlib import Path

from backend.app.config import settings

logger = logging.getLogger(__name__)


def save_media(data: bytes, subdir: str, filename: str) -> str:
    """Save media bytes to disk and return the URL path.

    Returns a path like ``/media/{subdir}/{filename}``.
    """
    dest_dir = settings.media_dir / subdir
    dest_dir.mkdir(parents=True, exist_ok=True)

    dest = dest_dir / filename
    dest.write_bytes(data)
    logger.info("Saved %d bytes to %s", len(data), dest)

    return f"/media/{subdir}/{filename}"


def get_media_path(url_path: str) -> Path:
    """Convert a URL path like ``/media/clips/abc.mp4`` to a filesystem Path."""
    stripped = url_path.lstrip("/")
    if stripped.startswith("media/"):
        stripped = stripped[len("media/"):]
    return settings.media_dir / stripped
