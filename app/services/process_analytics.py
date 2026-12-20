"""Process mining по журналу событий задач (Этап 8).

Считает MTTR, долю автозакрытий, эскалации, просроченные задачи, карту
переходов и выгрузку event log в CSV (XES/pm4py — фаза 2, ADR-016).
"""
import statistics
from collections import defaultdict
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import MaintenanceTask, TaskEvent
from app.models.common import as_utc, utcnow
from app.models.event import ACTIVITY_ESCALATED
from app.models.task import CLOSED_REASON_AUTO_OK, STATUS_CLOSED
from app.schemas.common import iso_utc
from app.services.monitoring import OPEN_TASK_STATUSES

TOP_TRANSITIONS_LIMIT = 10
# Ограничение выборки process_map: последние N задач (P1 A-04)
PROCESS_MAP_TASK_LIMIT = 1000

CSV_COLUMNS = ["case_id", "activity", "timestamp", "task_id", "equipment_id", "parameter"]


def _minutes_between(start, end) -> float:
    return (as_utc(end) - as_utc(start)).total_seconds() / 60.0


def _closed_tasks(db: Session) -> list[MaintenanceTask]:
    return list(
        db.scalars(
            select(MaintenanceTask).where(
                MaintenanceTask.status == STATUS_CLOSED,
                MaintenanceTask.closed_at.is_not(None),
            )
        )
    )


def _closed_metrics(tasks: list[MaintenanceTask]) -> tuple[float | None, float]:
    """MTTR и доля автозакрытий по одному списку closed-задач."""
    if not tasks:
        return None, 0.0
    mttr = round(
        float(
            statistics.median(
                _minutes_between(task.created_at, task.closed_at) for task in tasks
            )
        ),
        1,
    )
    auto_closed = sum(1 for task in tasks if task.closed_reason == CLOSED_REASON_AUTO_OK)
    return mttr, round(auto_closed / len(tasks), 4)


def mttr_minutes(db: Session) -> float | None:
    """Медиана времени закрытия (closed_at - created_at) по closed-задачам."""
    mttr, _share = _closed_metrics(_closed_tasks(db))
    return mttr


def auto_close_share(db: Session) -> float:
    """Доля closed-задач с closed_reason='auto_ok' (0..1)."""
    _mttr, share = _closed_metrics(_closed_tasks(db))
    return share


def escalation_count(db: Session) -> int:
    """Число эскалаций warn→crit по журналу task_event."""
    count = db.scalar(
        select(func.count())
        .select_from(TaskEvent)
        .where(TaskEvent.activity == ACTIVITY_ESCALATED)
    )
    return int(count or 0)


def open_overdue(db: Session, minutes: int | None = None) -> int:
    """Число открытых задач старше N минут (по умолчанию из настроек)."""
    if minutes is None:
        minutes = get_settings().open_overdue_minutes
    cutoff = utcnow() - timedelta(minutes=minutes)
    count = db.scalar(
        select(func.count())
        .select_from(MaintenanceTask)
        .where(
            MaintenanceTask.status.in_(OPEN_TASK_STATUSES),
            MaintenanceTask.created_at < cutoff,
        )
    )
    return int(count or 0)


def process_map(db: Session, limit: int = TOP_TRANSITIONS_LIMIT) -> list[dict]:
    """Карта переходов activity_from -> activity_to: count и медиана минут.

    Выборка ограничена последними PROCESS_MAP_TASK_LIMIT задачами и читает
    только нужные колонки событий, чтобы не грузить весь журнал в память (P1 A-04).
    """
    task_ids = list(
        db.scalars(
            select(MaintenanceTask.id)
            .order_by(MaintenanceTask.id.desc())
            .limit(PROCESS_MAP_TASK_LIMIT)
        ).all()
    )
    if not task_ids:
        return []
    events = db.execute(
        select(TaskEvent.task_id, TaskEvent.activity, TaskEvent.ts)
        .where(TaskEvent.task_id.in_(task_ids))
        .order_by(TaskEvent.task_id, TaskEvent.ts, TaskEvent.id)
    ).all()
    by_task: dict[int, list] = defaultdict(list)
    for event in events:
        by_task[event.task_id].append(event)

    durations: dict[tuple[str, str], list[float]] = defaultdict(list)
    for task_events in by_task.values():
        for prev, curr in zip(task_events, task_events[1:], strict=False):
            key = (prev.activity, curr.activity)
            durations[key].append(_minutes_between(prev.ts, curr.ts))

    rows = [
        {
            "activity_from": activity_from,
            "activity_to": activity_to,
            "count": len(values),
            "median_minutes": round(float(statistics.median(values)), 1),
        }
        for (activity_from, activity_to), values in durations.items()
    ]
    rows.sort(key=lambda row: (-row["count"], row["activity_from"], row["activity_to"]))
    return rows[:limit]


def get_process_summary(db: Session, overdue_minutes: int | None = None) -> dict:
    """Сводка process mining для API и дашборда."""
    mttr, share = _closed_metrics(_closed_tasks(db))
    return {
        "mttr_minutes": mttr,
        "auto_close_share": share,
        "escalation_count": escalation_count(db),
        "open_overdue": open_overdue(db, minutes=overdue_minutes),
        "top_transitions": process_map(db),
    }


def event_log_rows(db: Session) -> list[dict]:
    """Строки event log для CSV-экспорта (упорядочены по времени)."""
    rows = db.execute(
        select(
            TaskEvent.task_id,
            TaskEvent.activity,
            TaskEvent.ts,
            TaskEvent.actor,
            MaintenanceTask.equipment_id,
            MaintenanceTask.parameter,
        )
        .join(MaintenanceTask, TaskEvent.task_id == MaintenanceTask.id)
        .order_by(TaskEvent.ts, TaskEvent.id)
    ).all()
    return [
        {
            "case_id": row.task_id,
            "activity": row.activity,
            "timestamp": iso_utc(row.ts),
            "task_id": row.task_id,
            "equipment_id": row.equipment_id,
            "parameter": row.parameter,
        }
        for row in rows
    ]
