"""Запись событий жизненного цикла задач в task_event."""
from sqlalchemy.orm import Session

from app.models import MaintenanceTask, TaskEvent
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
