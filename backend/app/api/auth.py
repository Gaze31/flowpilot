"""A shared secret for the endpoints that changes things. Reading stays public."""

import secrets

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


async def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = get_settings().api_key
    if expected is None:
        return
    if x_api_key is None or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing or wrong X-API-Key header")


async def is_owner(x_api_key: str | None = Header(default=None)) -> bool:
    """True when the caller sent the right key. Used to hide private workflows from visitors."""
    expected = get_settings().api_key
    if expected is None:
        return True
    return x_api_key is not None and secrets.compare_digest(x_api_key, expected)
