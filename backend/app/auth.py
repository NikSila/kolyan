"""Telegram WebApp initData validation."""

from __future__ import annotations

import hashlib
import hmac
import json
from urllib.parse import parse_qs

from fastapi import Depends, HTTPException, Request

from backend.app.config import settings


def _validate_init_data(init_data: str, bot_token: str) -> dict:
    parsed = parse_qs(init_data)
    received_hash = parsed.pop("hash", [None])[0]
    if not received_hash:
        raise ValueError("Missing hash")

    data_check = "\n".join(
        f"{k}={v[0]}" for k, v in sorted(parsed.items())
    )

    secret_key = hmac.new(
        b"WebAppData", bot_token.encode(), hashlib.sha256
    ).digest()
    computed = hmac.new(
        secret_key, data_check.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed, received_hash):
        raise ValueError("Invalid hash")

    user_data = parsed.get("user", [None])[0]
    if not user_data:
        raise ValueError("Missing user")
    return json.loads(user_data)


async def get_current_user(request: Request) -> dict:
    init_data = request.headers.get("X-Telegram-Init-Data", "")
    if not init_data:
        raise HTTPException(status_code=401, detail="Missing initData")
    try:
        return _validate_init_data(init_data, settings.telegram_bot_token)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
