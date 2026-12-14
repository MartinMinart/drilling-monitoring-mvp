"""Схемы измерений."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ParameterCode


class MeasurementCreate(BaseModel):
    """Тело POST /api/measurements."""

    equipment_id: int
    parameter: ParameterCode
    value: float
    measured_at: datetime | None = None


class MeasurementOut(BaseModel):
    """Измерение в ответе API; status заполнит Этап 4."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    parameter: str
    value: float
    measured_at: datetime
    status: str | None = None
