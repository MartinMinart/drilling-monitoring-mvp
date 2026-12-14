"""Схемы задач на обслуживание."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer

from app.schemas.common import ParameterCode, PriorityCode, TaskStatusCode, iso_utc


class TaskCreate(BaseModel):
    """Тело POST /api/tasks."""

    equipment_id: int
    parameter: ParameterCode
    type: str
    priority: PriorityCode = "planned"


class TaskUpdate(BaseModel):
    """Тело PATCH /api/tasks/{id}: все поля опциональны.

    Явно переданный null для comment очищает комментарий (см. model_fields_set).
    """

    status: TaskStatusCode | None = None
    priority: PriorityCode | None = None
    comment: str | None = None


class TaskOut(BaseModel):
    """Задача в ответе API (статусы — коды)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_id: int
    parameter: str
    type: str
    priority: str
    status: str
    comment: str | None = None
    closed_reason: str | None = None
    created_at: datetime
    closed_at: datetime | None = None

    @field_serializer("created_at")
    def _serialize_created_at(self, value: datetime) -> str:
        return iso_utc(value)

    @field_serializer("closed_at")
    def _serialize_closed_at(self, value: datetime | None) -> str | None:
        return None if value is None else iso_utc(value)
