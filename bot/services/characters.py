"""Character library loader.

Reads characters from YAML and provides helpers to inject visual descriptions
into video generation prompts.
"""

from __future__ import annotations

import functools
from typing import Any

import yaml

from bot.config import settings


@functools.lru_cache(maxsize=1)
def load_characters() -> dict[str, dict[str, Any]]:
    lib_path = settings.characters_dir / "library.yaml"
    with open(lib_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("characters", {})


def get_characters_description() -> str:
    """Human-readable summary of all characters for the system prompt."""
    chars = load_characters()
    lines: list[str] = []
    for char_id, info in chars.items():
        lines.append(
            f"- {char_id}: {info['name']} — {info['description']} "
            f"(visual: {info['style_keywords']})"
        )
    return "\n".join(lines)


def enrich_scene_prompt(base_prompt: str, character_ids: list[str]) -> str:
    """Prepend character visual descriptions to a scene prompt."""
    chars = load_characters()
    parts: list[str] = []
    for cid in character_ids:
        if cid in chars:
            kw = chars[cid]["style_keywords"]
            parts.append(f"A character present: {kw}.")
    if parts:
        return " ".join(parts) + " " + base_prompt
    return base_prompt
