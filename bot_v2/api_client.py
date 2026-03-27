"""Async HTTP client for bot → backend API communication."""

from __future__ import annotations

import logging

import aiohttp

from bot_v2.config import settings

logger = logging.getLogger(__name__)

_TIMEOUT = aiohttp.ClientTimeout(total=10)


async def _get(path: str) -> dict | list | None:
    try:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.get(f"{settings.backend_url}{path}") as resp:
                if resp.status == 200:
                    return await resp.json()
                logger.warning("API GET %s → %s", path, resp.status)
    except Exception as e:
        logger.warning("API GET %s error: %s", path, e)
    return None


async def _post(path: str, json: dict | None = None) -> dict | None:
    try:
        async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
            async with session.post(f"{settings.backend_url}{path}", json=json or {}) as resp:
                if resp.status == 200:
                    return await resp.json()
                logger.warning("API POST %s → %s", path, resp.status)
    except Exception as e:
        logger.warning("API POST %s error: %s", path, e)
    return None


async def get_user_profile(tg_id: int) -> dict | None:
    """Fetch user profile from backend (balance, etc.)."""
    return await _get(f"/api/users/by-tg/{tg_id}")


async def get_user_assets_count(tg_id: int) -> dict:
    """Fetch asset counts for a user."""
    data = await _get(f"/api/users/by-tg/{tg_id}/counts")
    if data and isinstance(data, dict):
        return data
    return {"scripts": 0, "music": 0, "videos": 0, "clips": 0, "characters": 0, "balance": 0}


async def get_admin_stats(admin_id: int) -> dict | None:
    return await _post("/api/payments/admin/statistics", {"admin_id": admin_id})
