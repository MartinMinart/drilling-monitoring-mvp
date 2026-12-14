"""Роутер задач на обслуживание."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.models import Equipment, MaintenanceTask
from app.models.common import utcnow
from app.models.task import (
    CLOSED_REASON_MANUAL,
    STATUS_ASSIGNED,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_CREATED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
)
from app.schemas.common import TaskStatusCode
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/api", tags=["tasks"])

# Допустимые переходы (SPEC 3.4); автозакрытие выполняет monitoring на Этапе 4
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    STATUS_CREATED: {STATUS_ASSIGNED},
    STATUS_ASSIGNED: {STATUS_IN_PROGRESS},
    STATUS_IN_PROGRESS: {STATUS_DONE, STATUS_CANCELLED},
    STATUS_DONE: {STATUS_CLOSED},
}


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    task_status: TaskStatusCode | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[MaintenanceTask]:
    """Список задач; фильтр по коду статуса."""
    query = select(MaintenanceTask).order_by(MaintenanceTask.id)
    if task_status is not None:
        query = query.where(MaintenanceTask.status == task_status)
    return list(db.scalars(query))


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> MaintenanceTask:
    """Создать задачу вручную (автоматические задачи — Этап 4)."""
    if db.get(Equipment, payload.equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")

    task = MaintenanceTask(
        equipment_id=payload.equipment_id,
        parameter=payload.parameter,
        type=payload.type,
        priority=payload.priority,
        status=STATUS_CREATED,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> MaintenanceTask:
    """Изменить статус/приоритет/комментарий; недопустимый переход → 409."""
    task = db.get(MaintenanceTask, task_id)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if payload.status is not None and payload.status != task.status:
        allowed = ALLOWED_TRANSITIONS.get(task.status, set())
        if payload.status not in allowed:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Transition {task.status} -> {payload.status} is not allowed",
            )
        task.status = payload.status
        if task.status == STATUS_CLOSED:
            task.closed_at = utcnow()
            task.closed_reason = CLOSED_REASON_MANUAL

    if payload.priority is not None:
        task.priority = payload.priority
    if payload.comment is not None:
        task.comment = payload.comment

    db.commit()
    db.refresh(task)
    return task
