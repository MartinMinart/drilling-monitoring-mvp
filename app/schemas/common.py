"""Общие типы и помощники схем: коды и сериализация времени."""
from datetime import datetime, timezone
from typing import Literal

ParameterCode = Literal[
    "pressure_discharge",
    "pressure_inlet",
    "temperature_mud",
    "temperature_bearing",
    "temperature_reducer",
    "vibration",
    "stroke_rate",
    "compensator_pressure",
    "lube_pressure",
    "level_doliv",
    "current_motor",
    "power_kw",
    "motor_hours",
]
PriorityCode = Literal["planned", "urgent"]
TaskStatusCode = Literal["created", "assigned", "in_progress", "done", "closed", "cancelled"]


def iso_utc(value: datetime) -> str:
    """Сериализовать datetime как UTC ISO-8601 с суффиксом Z (контракт API.md)."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
