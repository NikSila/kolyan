from __future__ import annotations

from pydantic import BaseModel, Field


class CharacterRef(BaseModel):
    id: str = Field(description="Character ID from the library (e.g. 'kolyan', 'sanya')")


class Scene(BaseModel):
    description: str = Field(
        description="Detailed visual prompt for video generation. "
        "Describe setting, action, camera angle, lighting, mood."
    )
    characters: list[str] = Field(
        default_factory=list,
        description="List of character IDs that appear in this scene.",
    )
    duration: str = Field(
        default="8s",
        description="Scene duration: '4s', '6s', or '8s'.",
    )


class Script(BaseModel):
    title: str = Field(description="Short catchy title for the clip.")
    music_prompt: str = Field(
        description="Music style description: genre, mood, tempo, instruments."
    )
    lyrics: str = Field(
        description="Song lyrics in Russian. Use newlines to separate lines."
    )
    scenes: list[Scene] = Field(
        description="Ordered list of visual scenes for the music video (3-5 scenes)."
    )
    kolyan_message: str = Field(
        description="A short message from Kolyan to the user about the clip, in his style."
    )
