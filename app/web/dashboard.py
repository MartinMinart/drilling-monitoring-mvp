"""Веб-дашборд: HTML-страницы, HTMX-фрагменты и UI-действия демо (SPEC 5)."""
import threading
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.config import get_settings
from app.models import (
    DigitalPassport,
    Equipment,
    MaintenanceHistory,
    MaintenanceTask,
    Measurement,
    Regulation,
)
from app.models.common import as_utc, utcnow
from app.models.task import (
    PRIORITY_URGENT,
    STATUS_ASSIGNED,
    STATUS_CLOSED,
    STATUS_CREATED,
    STATUS_IN_PROGRESS,
)
from app.services.demo import ensure_demo_mode, reset_demo_data, trigger_accident
from app.services.monitoring import (
    STATUS_RANK,
    classify_status,
    equipment_status,
    find_regulation,
)
from app.services.process_analytics import get_process_summary
from app.web.labels import (
    PARAMETER_ORDER,
    activity_label,
    parameter_label,
    priority_label,
    status_badge_class,
    status_label,
    status_title,
    task_status_label,
)

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/templates")

# Активные задачи в UI (SPEC 5: created / assigned / in_progress)
ACTIVE_TASK_STATUSES = (STATUS_CREATED, STATUS_ASSIGNED, STATUS_IN_PROGRESS)

# Глобальный cooldown UI-демо: 10 секунд на любое действие
DEMO_COOLDOWN = timedelta(seconds=10)
_demo_lock = threading.Lock()
_last_demo_action_at: datetime | None = None


def reset_demo_cooldown() -> None:
    """Сбросить cooldown демо (используется тестами и сбросом состояния)."""
    global _last_demo_action_at
    with _demo_lock:
        _last_demo_action_at = None


def _acquire_demo_slot() -> None:
    """Проверить глобальный cooldown; при слишком частом вызове — 429."""
    global _last_demo_action_at
    now = utcnow()
    with _demo_lock:
        if _last_demo_action_at is not None:
            elapsed = now - _last_demo_action_at
            if elapsed < DEMO_COOLDOWN:
                wait_seconds = int((DEMO_COOLDOWN - elapsed).total_seconds()) + 1
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Подождите: демо-действие доступно раз в 10 секунд ({wait_seconds} с)",
                )
        _last_demo_action_at = now


def _equipment_rows(db: Session) -> list[dict]:
    """Строки таблицы светофора: статус и критичные параметры."""
    rows: list[dict] = []
    for equipment in db.scalars(select(Equipment)):
        value_status, critical_params = equipment_status(db, equipment)
        rows.append(
            {
                "id": equipment.id,
                "model": equipment.model,
                "serial_no": equipment.serial_no,
                "site": equipment.site,
                "status": value_status,
                "status_label": status_label(value_status),
                "status_title": status_title(value_status),
                "status_class": status_badge_class(value_status),
                "critical_params": [parameter_label(item) for item in critical_params],
            }
        )
    rows.sort(key=lambda row: (STATUS_RANK.get(row["status"], len(STATUS_RANK)), row["id"]))
    return rows


def _active_tasks(db: Session) -> list[dict]:
    """Открытые задачи для блока «Активные задачи» (сначала срочные)."""
    tasks = db.scalars(
        select(MaintenanceTask).where(MaintenanceTask.status.in_(ACTIVE_TASK_STATUSES))
    ).all()

    rows: list[dict] = []
    for task in tasks:
        equipment = db.get(Equipment, task.equipment_id)
        rows.append(
            {
                "id": task.id,
                "equipment_id": task.equipment_id,
                "model": equipment.model if equipment is not None else "—",
                "parameter": parameter_label(task.parameter),
                "type": task.type,
                "priority": task.priority,
                "priority_label": priority_label(task.priority),
                "priority_class": "priority-urgent" if task.priority == PRIORITY_URGENT else "",
                "status_label": task_status_label(task.status),
                "created_at": as_utc(task.created_at).strftime("%d.%m %H:%M"),
            }
        )
    rows.sort(key=lambda row: (0 if row["priority"] == PRIORITY_URGENT else 1, row["id"]))
    return rows


def _events_log(db: Session) -> list[dict]:
    """Последние 10 событий: задачи created/closed и критические измерения."""
    events: list[dict] = []

    tasks = db.scalars(
        select(MaintenanceTask)
        .where(MaintenanceTask.status.in_((STATUS_CREATED, STATUS_CLOSED)))
        .order_by(MaintenanceTask.id.desc())
        .limit(5)
    ).all()
    for task in tasks:
        equipment = db.get(Equipment, task.equipment_id)
        is_closed = task.status == STATUS_CLOSED
        moment = task.closed_at if is_closed and task.closed_at is not None else task.created_at
        events.append(
            {
                "sort_at": as_utc(moment),
                "timestamp": as_utc(moment).strftime("%d.%m %H:%M:%S"),
                "equipment_name": equipment.model if equipment is not None else "—",
                "description": (
                    f"Закрыта задача: {parameter_label(task.parameter)}"
                    if is_closed
                    else f"Создана задача: {parameter_label(task.parameter)}"
                ),
                "level_class": (
                    "badge-crit event-crit"
                    if task.priority == PRIORITY_URGENT
                    else "badge-unknown event-info"
                ),
                "level_label": priority_label(task.priority),
            }
        )

    measurements = db.scalars(
        select(Measurement)
        .order_by(Measurement.measured_at.desc(), Measurement.id.desc())
        .limit(20)
    ).all()
    for measurement in measurements:
        equipment = db.get(Equipment, measurement.equipment_id)
        if equipment is None:
            continue
        regulation = find_regulation(db, equipment.type, measurement.parameter)
        if regulation is None:
            continue
        if classify_status(measurement.value, regulation) != "crit":
            continue
        events.append(
            {
                "sort_at": as_utc(measurement.measured_at),
                "timestamp": as_utc(measurement.measured_at).strftime("%d.%m %H:%M:%S"),
                "equipment_name": equipment.model,
                "description": (
                    f"Критично: {parameter_label(measurement.parameter)} {measurement.value:g}"
                ),
                "level_class": "badge-crit event-crit",
                "level_label": "Критично",
            }
        )

    events.sort(key=lambda event: event["sort_at"], reverse=True)
    for event in events:
        event.pop("sort_at", None)
    return events[:10]


def _process_context(db: Session) -> dict:
    """Сводка process mining с русскими подписями переходов."""
    summary = get_process_summary(db)
    for transition in summary["top_transitions"]:
        transition["from_label"] = activity_label(transition["activity_from"])
        transition["to_label"] = activity_label(transition["activity_to"])
    return summary


def _chart_payload(db: Session, equipment: Equipment) -> dict:
    """Данные графика: последние 60 точек по каждому параметру (в хронологии)."""
    regulations = db.scalars(
        select(Regulation).where(Regulation.equipment_type == equipment.type)
    ).all()
    regulations.sort(
        key=lambda reg: (
            PARAMETER_ORDER.index(reg.parameter)
            if reg.parameter in PARAMETER_ORDER
            else len(PARAMETER_ORDER),
            reg.id,
        )
    )

    charts: dict[str, dict] = {}
    for regulation in regulations:
        points = list(
            db.scalars(
                select(Measurement)
                .where(
                    Measurement.equipment_id == equipment.id,
                    Measurement.parameter == regulation.parameter,
                )
                .order_by(Measurement.measured_at.desc(), Measurement.id.desc())
                .limit(60)
            )
        )
        points.reverse()
        charts[regulation.parameter] = {
            "label": f"{parameter_label(regulation.parameter)}, {regulation.unit}",
            "unit": regulation.unit,
            "labels": [as_utc(point.measured_at).strftime("%d.%m %H:%M:%S") for point in points],
            "values": [point.value for point in points],
            "warn_min": regulation.warn_min,
            "warn_max": regulation.warn_max,
            "crit_min": regulation.crit_min,
            "crit_max": regulation.crit_max,
        }
    return charts


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Страница дашборда: таблица светофора, активные задачи, кнопки демо."""
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "request": request,
            "title": "Дашборд",
            "rows": _equipment_rows(db),
            "tasks": _active_tasks(db),
            "demo_mode": get_settings().demo_mode,
            "cooldown_seconds": int(DEMO_COOLDOWN.total_seconds()),
            "events": _events_log(db),
            "process": _process_context(db),
        },
    )


@router.get("/dashboard/table", response_class=HTMLResponse)
def dashboard_table(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """HTMX-фрагмент таблицы оборудования (обновление каждые 5 с)."""
    return templates.TemplateResponse(
        request,
        "_equipment_table.html",
        {"request": request, "rows": _equipment_rows(db)},
    )


@router.get("/dashboard/tasks", response_class=HTMLResponse)
def dashboard_tasks(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """HTMX-фрагмент активных задач (обновление каждые 10 с и после демо-действий)."""
    return templates.TemplateResponse(
        request,
        "_active_tasks.html",
        {"request": request, "tasks": _active_tasks(db)},
    )


@router.get("/dashboard/events", response_class=HTMLResponse)
def dashboard_events(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """HTMX-фрагмент журнала событий (последние 10, обновление каждые 10 с)."""
    return templates.TemplateResponse(
        request,
        "_events_log.html",
        {"request": request, "events": _events_log(db)},
    )


@router.get("/dashboard/process", response_class=HTMLResponse)
def dashboard_process(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """HTMX-фрагмент карточки «Процесс ТО» (обновление каждые 30 с)."""
    return templates.TemplateResponse(
        request,
        "_process_card.html",
        {"request": request, "process": _process_context(db)},
    )


def _demo_response(request: Request, db: Session, action) -> HTMLResponse:
    """Общая обёртка UI-демо: demo_mode, cooldown, действие, фрагмент таблицы."""
    ensure_demo_mode()
    _acquire_demo_slot()
    action(db)
    return templates.TemplateResponse(
        request,
        "_equipment_table.html",
        {"request": request, "rows": _equipment_rows(db)},
        headers={"HX-Trigger": "tasks-changed"},
    )


@router.post("/dashboard/demo/accident", response_class=HTMLResponse)
def demo_accident_ui(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Кнопка «Смоделировать аварию»: crit-измерение + задача + cooldown."""
    return _demo_response(request, db, trigger_accident)


@router.post("/dashboard/demo/reset", response_class=HTMLResponse)
def demo_reset_ui(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Кнопка «Сбросить демо»: очистить измерения/задачи/историю и пересеять."""
    return _demo_response(request, db, reset_demo_data)


@router.get("/equipment/{equipment_id}", response_class=HTMLResponse)
def equipment_page(
    equipment_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Карточка оборудования: паспорт, история ТО и график тренда (Chart.js)."""
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        return templates.TemplateResponse(
            request,
            "404.html",
            {"request": request, "title": "Не найдено"},
            status_code=status.HTTP_404_NOT_FOUND,
        )

    passport = db.scalar(
        select(DigitalPassport).where(DigitalPassport.equipment_id == equipment.id)
    )
    history = list(
        db.scalars(
            select(MaintenanceHistory)
            .where(MaintenanceHistory.equipment_id == equipment.id)
            .order_by(MaintenanceHistory.date.desc())
        )
    )
    value_status, critical_params = equipment_status(db, equipment)
    charts = _chart_payload(db, equipment)

    return templates.TemplateResponse(
        request,
        "equipment.html",
        {
            "request": request,
            "title": f"{equipment.model} — карточка",
            "equipment": equipment,
            "passport": passport,
            "history": history,
            "status": value_status,
            "status_label": status_label(value_status),
            "status_title": status_title(value_status),
            "status_class": status_badge_class(value_status),
            "critical_params": [parameter_label(item) for item in critical_params],
            "charts": charts,
            "has_measurements": any(series["values"] for series in charts.values()),
        },
    )
