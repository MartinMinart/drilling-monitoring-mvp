"""Схемы измерений."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer

from app.schemas.common import ParameterCode, iso_utc


class MeasurementCreate(BaseModel):
    """Тело POST /api/measurements."""

    equipment_id: int
    parameter: ParameterCode
    value: float
    measured_at: datetime | None = None


class MeasurementOut(BaseModel):
    """Измерение в ответе API; status считает services/monitoring."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    parameter: str
    value: float
    measured_at: datetime
    status: str | None = None

    @field_serializer("measured_at")
    def _serialize_measured_at(self, value: datetime) -> str:
        return iso_utc(value)
