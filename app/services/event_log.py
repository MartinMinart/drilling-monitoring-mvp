"""Запись событий задач (task_event) и смены статусов (status_event)."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.models import MaintenanceTask, StatusEvent, TaskEvent
from app.models.common import utcnow


def log_task_event(
    db: Session,
    task: MaintenanceTask,
    activity: str,
    actor: str = "system",
    details: str | None = None,
) -> TaskEvent:
    """Добавить событие задачи в сессию (без commit).

    У задачи должен быть id: вызывающий код делает flush перед вызовом.
    """
    event = TaskEvent(
        task_id=task.id,
        ts=utcnow(),
        activity=activity,
        actor=actor,
        details=details,
    )
    db.add(event)
    return event


def log_status_event(
    db: Session,
    equipment_id: int,
    parameter: str,
    status_value: str,
    ts: datetime | None = None,
    actor: str = "system",
    details: str | None = None,
) -> StatusEvent:
    """Добавить событие смены статуса параметра в сессию (без commit)."""
    event = StatusEvent(
        equipment_id=equipment_id,
        parameter=parameter,
        status=status_value,
        ts=ts if ts is not None else utcnow(),
        actor=actor,
        details=details,
    )
    db.add(event)
    return event
