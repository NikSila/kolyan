"""Persistent storage for the welcome media set by admin.

Saves to a JSON file so it survives bot restarts.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import TypedDict

logger = logging.getLogger(__name__)

_STORE_PATH = Path(__file__).resolve().parent / "welcome_media.json"


class WelcomeMedia(TypedDict, total=False):
    type: str        # "sticker" | "photo" | "animation" | "video"
    file_id: str     # Telegram file_id


def load() -> WelcomeMedia | None:
    """Load the saved welcome media, or None if not set."""
    if not _STORE_PATH.exists():
        return None
    try:
        data = json.loads(_STORE_PATH.read_text(encoding="utf-8"))
        if data.get("type") and data.get("file_id"):
            return data
    except Exception as e:
        logger.warning("Failed to load welcome media: %s", e)
    return None


def save(media_type: str, file_id: str) -> None:
    """Save the welcome media."""
    data: WelcomeMedia = {"type": media_type, "file_id": file_id}
    _STORE_PATH.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    logger.info("Welcome media saved: type=%s file_id=%s", media_type, file_id[:20])


def clear() -> None:
    """Remove the saved welcome media (revert to default 🎰)."""
    if _STORE_PATH.exists():
        _STORE_PATH.unlink()
        logger.info("Welcome media cleared")
