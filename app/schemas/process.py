"""Схемы process mining (Этап 8)."""
from pydantic import BaseModel


class TransitionOut(BaseModel):
    """Агрегат перехода между activity."""

    activity_from: str
    activity_to: str
    count: int
    median_minutes: float


class ProcessSummaryOut(BaseModel):
    """Ответ GET /api/process/summary."""

    mttr_minutes: float | None
    auto_close_share: float
    escalation_count: int
    open_overdue: int
    top_transitions: list[TransitionOut]
