"""Схемы задач на обслуживание."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.common import ParameterCode, PriorityCode, TaskStatusCode


class TaskCreate(BaseModel):
    """Тело POST /api/tasks."""

    equipment_id: int
    parameter: ParameterCode
    type: str
    priority: PriorityCode = "planned"


class TaskUpdate(BaseModel):
    """Тело PATCH /api/tasks/{id}: все поля опциональны."""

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
