"""Общие типы схем: коды параметров, приоритетов и статусов (SPEC 3.1-3.2)."""
from typing import Literal

ParameterCode = Literal["pressure", "temperature", "vibration", "motor_hours"]
PriorityCode = Literal["planned", "urgent"]
TaskStatusCode = Literal["created", "assigned", "in_progress", "done", "closed", "cancelled"]
