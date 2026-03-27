"""Pydantic request/response schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


# --- Users ---

class UserOut(BaseModel):
    tg_id: int
    username: str | None = None
    first_name: str | None = None
    balance: int = 0


# --- Characters ---

class CharacterCreate(BaseModel):
    name: str = Field(max_length=255)
    description: str = ""
    style_keywords: str = ""


class CharacterUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None
    style_keywords: str | None = None


class CharacterOut(BaseModel):
    id: int
    name: str
    description: str
    style_keywords: str
    image_url: str | None = None
    is_default: bool = False
    created_at: datetime


# --- Scripts ---

class SceneIn(BaseModel):
    description: str
    characters: list[int] = Field(default_factory=list, description="Character IDs")
    duration: str = "8s"


class ScriptGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    style: str = "cinematic"
    language: str = "ru"
    character_ids: list[int] = Field(default_factory=list)
    scene_count: int = Field(default=4, ge=2, le=8)


class SceneOut(BaseModel):
    description: str
    characters: list[str] = []
    duration: str = "8s"


class ScriptOut(BaseModel):
    id: int
    title: str
    music_prompt: str
    lyrics: str
    scenes: list[SceneOut] = []
    style: str
    language: str = "ru"
    created_at: datetime


class SceneEdit(BaseModel):
    description: str = Field(min_length=3, max_length=4000)
    characters: list[str] = Field(default_factory=list)
    duration: str = Field(default="8s", min_length=1, max_length=20)


class ScriptUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    music_prompt: str | None = Field(default=None, max_length=4000)
    lyrics: str | None = Field(default=None, max_length=20000)
    style: str | None = Field(default=None, min_length=1, max_length=100)
    language: str | None = Field(default=None, min_length=2, max_length=10)
    scenes: list[SceneEdit] | None = None


# --- Music ---

class MusicGenerateRequest(BaseModel):
    script_id: int | None = None
    music_prompt: str = ""
    lyrics: str = ""


class AssetOut(BaseModel):
    id: int
    type: str
    title: str
    file_url: str
    script_id: int | None = None
    created_at: datetime


# --- Video ---

class VideoGenerateRequest(BaseModel):
    script_id: int | None = None
    prompt: str = ""
    character_ids: list[int] = Field(default_factory=list)


class VideoGenerateFromScriptRequest(BaseModel):
    script_id: int
    character_ids: list[int] = Field(default_factory=list)
    scene_indices: list[int] = Field(default_factory=list)
    scene_count: int | None = Field(default=None, ge=1)


class VideoJobOut(BaseModel):
    id: int
    script_id: int
    status: str
    total_scenes: int
    completed_scenes: int
    asset_ids: list[int] = Field(default_factory=list)
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


# --- Clips ---

class ClipAssembleRequest(BaseModel):
    video_ids: list[int]
    music_id: int | None = None


# --- Payments ---

class TopUpRequest(BaseModel):
    amount: int = Field(ge=50, le=10000)


class TopUpResponse(BaseModel):
    payment_id: int
    amount: int
    payment_url: str
    status: str = "pending"


class PaymentOut(BaseModel):
    id: int
    amount: int
    status: str
    created_at: datetime


class BalanceOut(BaseModel):
    balance: int
    payments: list[PaymentOut] = []
