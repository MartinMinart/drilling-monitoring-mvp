"""Зависимости FastAPI: сессия БД и проверка X-API-Key."""
import secrets

from fastapi import Header, HTTPException, status

from app.config import get_settings
from app.database import get_db

__all__ = ["get_db", "require_api_key"]


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    """Сверить X-API-Key с настройкой; при несовпадении — 401."""
    expected = get_settings().api_key
    if x_api_key is None or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key",
        )
