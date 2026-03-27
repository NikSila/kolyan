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


# --- Clips ---

class ClipAssembleRequest(BaseModel):
    video_ids: list[int]
    music_id: int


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
