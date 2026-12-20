"""Роутер задач на обслуживание."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.models import Equipment, MaintenanceTask
from app.models.common import utcnow
from app.models.event import ACTIVITY_CREATED, ACTIVITY_ESCALATED
from app.models.task import (
    CLOSED_REASON_CANCELLED,
    CLOSED_REASON_MANUAL,
    PRIORITY_PLANNED,
    PRIORITY_URGENT,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_CREATED,
)
from app.schemas.common import TaskStatusCode
from app.schemas.task import TaskCreate, TaskOut, TaskUpdate
from app.services.event_log import log_task_event
from app.services.monitoring import ALLOWED_TRANSITIONS, open_task

router = APIRouter(prefix="/api", tags=["tasks"])


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    task_status: TaskStatusCode | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[MaintenanceTask]:
    """Список задач; фильтр по коду статуса, пагинация limit/offset."""
    query = select(MaintenanceTask).order_by(MaintenanceTask.id)
    if task_status is not None:
        query = query.where(MaintenanceTask.status == task_status)
    query = query.offset(offset).limit(limit)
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
    if open_task(db, payload.equipment_id, payload.parameter) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Open task already exists for this equipment and parameter",
        )

    task = MaintenanceTask(
        equipment_id=payload.equipment_id,
        parameter=payload.parameter,
        type=payload.type,
        priority=payload.priority,
        status=STATUS_CREATED,
    )
    try:
        db.add(task)
        db.flush()
        log_task_event(
            db,
            task,
            ACTIVITY_CREATED,
            actor="api",
            details=f"priority={task.priority}",
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Open task already exists for this equipment and parameter",
        ) from None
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
        details = None
        if task.status in {STATUS_CLOSED, STATUS_CANCELLED}:
            task.closed_at = utcnow()
            task.closed_reason = (
                CLOSED_REASON_MANUAL
                if task.status == STATUS_CLOSED
                else CLOSED_REASON_CANCELLED
            )
            details = f"closed_reason={task.closed_reason}"
        log_task_event(db, task, payload.status, actor="api", details=details)

    if payload.priority is not None and payload.priority != task.priority:
        if task.priority == PRIORITY_PLANNED and payload.priority == PRIORITY_URGENT:
            log_task_event(
                db,
                task,
                ACTIVITY_ESCALATED,
                actor="api",
                details="manual planned -> urgent",
            )
        task.priority = payload.priority
    # comment=null — осознанная очистка, поэтому смотрим model_fields_set
    if "comment" in payload.model_fields_set:
        task.comment = payload.comment

    db.commit()
    db.refresh(task)
    return task
