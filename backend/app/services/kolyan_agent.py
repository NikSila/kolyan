"""Kolyan AI Agent — scriptwriter powered by Google Gemini.

Generates a structured clip script (title, lyrics, scenes, music prompt)
from a user request. The Kolyan persona is used only for kolyan_message;
generated content (lyrics, scene descriptions) is written in the requested style.
"""

from __future__ import annotations

import json
import logging

from google.genai import types

from backend.app.config import settings
from backend.app.services.genai_client import make_client

logger = logging.getLogger(__name__)

LANG_LABELS = {
    "ru": {"name": "русском", "en_name": "Russian"},
    "en": {"name": "английском", "en_name": "English"},
}

SYSTEM_PROMPT = """\
Ты — AI-сценарист музыкальных клипов.

Твоя задача: получить от пользователя тему для клипа и создать полный сценарий
в стиле «{style}».

ЯЗЫК КОНТЕНТА: {lang_name_upper}
- Тексты песен (lyrics) пиши на {lang_name_upper} языке.
- Название (title) на {lang_name_upper} языке.
- Если в сцене есть диалоги или речь персонажей — они тоже на {lang_name_upper} языке. \
Укажи реплики в описании сцены: «Character says: "..."».

ПРАВИЛА:
1. Пиши тексты песен (lyrics) в стиле «{style}», на {lang_name_upper} языке.
2. Описания сцен (description) пиши на АНГЛИЙСКОМ — они пойдут в видео-генератор. \
Но если персонажи говорят, включи их реплики на {lang_name_upper} языке \
в description (видео-генератор озвучит их).
3. Описания сцен должны быть подробными: что происходит, где, какой свет, \
ракурс камеры, настроение.
4. Если указаны персонажи — используй их визуальные описания прямо в description сцены.
5. Делай РОВНО {scene_count} сцен, каждая по 8 секунд.
6. music_prompt пиши на АНГЛИЙСКОМ — описание стиля музыки, жанр, темп, \
инструменты, настроение. Add note: "vocals in {lang_en}".
7. kolyan_message — короткое сообщение пользователю от лица Коляна, \
простого пацана с Уралмаша, по-русски, немного грубоватое, но с душой.

ДОСТУПНЫЕ ПЕРСОНАЖИ:
{characters}

Верни ТОЛЬКО валидный JSON, соответствующий указанной схеме. Никакого текста до или после JSON.
"""


def _build_system_prompt(
    style: str,
    language: str,
    character_descriptions: list[str],
    scene_count: int,
) -> str:
    lang = LANG_LABELS.get(language, LANG_LABELS["ru"])
    chars_block = "\n".join(
        f"- {desc}" for desc in character_descriptions
    ) if character_descriptions else "(нет персонажей)"
    return SYSTEM_PROMPT.format(
        style=style,
        lang_name_upper=lang["name"],
        lang_en=lang["en_name"],
        characters=chars_block,
        scene_count=scene_count,
    )


SCRIPT_SCHEMA = types.Schema(
    type=types.Type.OBJECT,
    required=["title", "music_prompt", "lyrics", "scenes", "kolyan_message"],
    properties={
        "title": types.Schema(type=types.Type.STRING),
        "music_prompt": types.Schema(type=types.Type.STRING),
        "lyrics": types.Schema(type=types.Type.STRING),
        "scenes": types.Schema(
            type=types.Type.ARRAY,
            items=types.Schema(
                type=types.Type.OBJECT,
                required=["description", "characters", "duration"],
                properties={
                    "description": types.Schema(type=types.Type.STRING),
                    "characters": types.Schema(
                        type=types.Type.ARRAY,
                        items=types.Schema(type=types.Type.STRING),
                    ),
                    "duration": types.Schema(type=types.Type.STRING),
                },
            ),
        ),
        "kolyan_message": types.Schema(type=types.Type.STRING),
    },
)


async def generate_script(
    prompt: str,
    style: str = "cinematic",
    language: str = "ru",
    scene_count: int = 4,
    character_descriptions: list[str] | None = None,
) -> dict:
    """Call Gemini to produce a structured clip script from a user's idea.

    Returns a plain dict with keys:
    title, music_prompt, lyrics, scenes, kolyan_message.
    """
    if character_descriptions is None:
        character_descriptions = []

    client = make_client()

    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=_build_system_prompt(
                style,
                language,
                character_descriptions,
                scene_count,
            ),
            response_mime_type="application/json",
            response_schema=SCRIPT_SCHEMA,
            temperature=1.0,
        ),
    )

    raw = response.text
    logger.info("Gemini raw script response length: %d", len(raw))

    data: dict = json.loads(raw)

    target_scene_count = max(2, min(8, scene_count))
    scenes = data.get("scenes", [])
    if len(scenes) > target_scene_count:
        data["scenes"] = scenes[:target_scene_count]
    elif len(scenes) < target_scene_count:
        # Keep API contract stable even if model returned fewer scenes.
        while len(scenes) < target_scene_count:
            scenes.append(
                {
                    "description": "Continuation scene preserving mood and character continuity.",
                    "characters": [],
                    "duration": "8s",
                }
            )
        data["scenes"] = scenes

    return data
