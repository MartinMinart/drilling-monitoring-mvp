"""Вспомогательные функции API."""
from datetime import datetime, timezone


def as_utc(value: datetime) -> datetime:
    """Привести datetime к UTC (SQLite хранит время без смещения)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
