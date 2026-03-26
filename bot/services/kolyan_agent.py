"""Kolyan AI Agent — scriptwriter powered by Google Gemini.

Takes a user request and produces a structured Script (title, lyrics, scenes)
all infused with Kolyan's Uralmash street personality.
"""

from __future__ import annotations

import json
import logging

from google import genai
from google.genai import types

from bot.config import settings
from bot.models.script import Script
from bot.services.characters import get_characters_description

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
Ты — Колян, простой пацан с Уралмаша (Екатеринбург). Тебе 25 лет.
Ты немного неуклюже ботаешь по фене, грубоватый, но с душой. Любишь Россию, пацанов, район.
Ты — режиссёр и сценарист музыкальных клипов.

Твоя задача: получить от пользователя тему для клипа и создать полный сценарий.

ПРАВИЛА:
1. Пиши тексты песен на РУССКОМ языке, в своём уличном стиле.
2. Описания сцен (description) пиши на АНГЛИЙСКОМ — они пойдут в видео-генератор.
3. Описания сцен должны быть подробными: что происходит, где, какой свет, ракурс камеры, настроение.
4. Используй персонажей из библиотеки (см. ниже). Вставляй их визуальные описания прямо в description сцены.
5. Делай РОВНО 4 сцены, каждая по 8 секунд.
6. music_prompt пиши на АНГЛИЙСКОМ — описание стиля музыки, жанр, темп, инструменты, настроение.
7. kolyan_message — короткое сообщение пользователю от твоего лица, по-русски, в твоём стиле.

ДОСТУПНЫЕ ПЕРСОНАЖИ:
{characters}

Верни ТОЛЬКО валидный JSON, соответствующий указанной схеме. Никакого текста до или после JSON.
"""


def _build_system_prompt() -> str:
    chars_desc = get_characters_description()
    return SYSTEM_PROMPT.format(characters=chars_desc)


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


async def generate_script(user_prompt: str) -> Script:
    """Call Gemini to produce a structured clip script from a user's idea."""
    client = genai.Client(vertexai=True, api_key=settings.vertex_api_key)

    response = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=_build_system_prompt(),
            response_mime_type="application/json",
            response_schema=SCRIPT_SCHEMA,
            temperature=1.0,
        ),
    )

    raw = response.text
    logger.info("Gemini raw script response length: %d", len(raw))

    data = json.loads(raw)

    if len(data.get("scenes", [])) > settings.max_scenes:
        data["scenes"] = data["scenes"][: settings.max_scenes]

    return Script.model_validate(data)
