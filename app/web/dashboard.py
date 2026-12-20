"""Веб-дашборд: HTML-страницы, HTMX-фрагменты и UI-действия демо (SPEC 5)."""
import json
import threading
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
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
    equipment_statuses,
)
from app.services.process_analytics import get_process_summary
from app.services.simulator import run_simulator_step
from app.web.labels import (
    PARAMETER_ORDER,
    activity_label,
    parameter_label,
    priority_label,
    role_label,
    status_badge_class,
    status_label,
    status_title,
    task_status_label,
    type_label,
)

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/templates")
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "synthetic"
PISTON_TABLE_PATH = DATA_DIR / "pump_piston_table.json"


def _format_pressure(value: float) -> str:
    """Число МПа для UI: десятичная запятая, без лишних нулей."""
    return f"{value:g}".replace(".", ",")


templates.env.filters["pressure"] = _format_pressure


@lru_cache(maxsize=1)
def _piston_table() -> dict:
    """Справочник диаметров поршня и уставок КП 50-400 из РЭ (data/synthetic)."""
    with PISTON_TABLE_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _piston_reference(equipment: Equipment) -> dict | None:
    """Справочник по диаметру поршня для буровых насосов УНБТ; иначе None."""
    if equipment.type != "mud_pump":
        return None
    for key, reference in _piston_table()["units"].items():
        aliases = reference.get("aliases", [key])
        if equipment.model == key or equipment.model in aliases:
            rows = reference["rows"]
            default = reference.get("default_diameter_mm", rows[0]["diameter_mm"])
            selected = next(
                (row for row in rows if row["diameter_mm"] == default), rows[0]
            )
            return {
                "key": key,
                "label": reference.get("label", key),
                "source": reference.get("source", ""),
                "rows": rows,
                "selected": selected,
            }
    return None

# Активные задачи в UI (SPEC 5: created / assigned / in_progress)
ACTIVE_TASK_STATUSES = (STATUS_CREATED, STATUS_ASSIGNED, STATUS_IN_PROGRESS)

# PDF-руководства (заглушки) и периоды графика тренда
MANUALS_DIR = Path(__file__).resolve().parent.parent / "static" / "manuals"

Period = Literal["day", "week", "month"]
PERIOD_HOURS: dict[str, int] = {"day": 24, "week": 168, "month": 720}
PERIOD_LABELS: dict[str, str] = {"day": "24 часа", "week": "7 дней", "month": "30 дней"}
PERIOD_TICK_FORMATS: dict[str, str] = {
    "day": "%H:%M",
    "week": "%d.%m %H:%M",
    "month": "%d.%m",
}
PERIOD_MAX_POINTS: dict[str, int] = {"day": 144, "week": 336, "month": 720}
MAX_SOURCE_POINTS = 5000

# Глобальный cooldown UI-демо: 10 секунд на любое действие
DEMO_COOLDOWN = timedelta(seconds=10)
_demo_lock = threading.Lock()
_last_demo_action_at: datetime | None = None


def reset_demo_cooldown() -> None:
    """Сбросить cooldown демо (используется тестами и сбросом состояния)."""
    global _last_demo_action_at
    with _demo_lock:
        _last_demo_action_at = None


def _ensure_same_origin(request: Request) -> None:
    """Отклонить UI POST с чужого Origin/Referer (CSRF-защита, P1 A-02).

    Сравнивается netloc источника с заголовком Host запроса. Если браузер не
    прислал ни Origin, ни Referer (не-браузерный клиент) — запрос допускается.
    """
    host = (request.headers.get("host") or "").strip().lower()
    origin = request.headers.get("origin")
    source = origin if origin is not None else request.headers.get("referer")
    if source is None:
        return
    if not host or urlparse(source).netloc.lower() != host:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cross-origin request forbidden",
        )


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
    equipments = list(db.scalars(select(Equipment)).all())
    statuses = equipment_statuses(db, equipments)
    rows: list[dict] = []
    for equipment in equipments:
        value_status, critical_params = statuses[equipment.id]
        rows.append(
            {
                "id": equipment.id,
                "model": equipment.model,
                "serial_no": equipment.serial_no,
                "site": equipment.site,
                "type": equipment.type,
                "role": equipment.role,
                "type_label": type_label(equipment.type),
                "role_label": role_label(equipment.role),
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
    tasks = list(
        db.scalars(
            select(MaintenanceTask).where(MaintenanceTask.status.in_(ACTIVE_TASK_STATUSES))
        ).all()
    )
    equipment_ids = {task.equipment_id for task in tasks}
    models_by_id: dict[int, str] = {}
    if equipment_ids:
        models_by_id = dict(
            db.execute(
                select(Equipment.id, Equipment.model).where(Equipment.id.in_(equipment_ids))
            ).all()
        )

    rows: list[dict] = []
    for task in tasks:
        rows.append(
            {
                "id": task.id,
                "equipment_id": task.equipment_id,
                "model": models_by_id.get(task.equipment_id, "—"),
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
    equipment_map = {
        row.id: (row.model, row.type)
        for row in db.execute(select(Equipment.id, Equipment.model, Equipment.type)).all()
    }
    regulations = {
        (regulation.equipment_type, regulation.parameter): regulation
        for regulation in db.scalars(select(Regulation)).all()
    }

    tasks = db.scalars(
        select(MaintenanceTask)
        .where(MaintenanceTask.status.in_((STATUS_CREATED, STATUS_CLOSED)))
        .order_by(MaintenanceTask.id.desc())
        .limit(5)
    ).all()
    for task in tasks:
        equipment_info = equipment_map.get(task.equipment_id)
        is_closed = task.status == STATUS_CLOSED
        moment = task.closed_at if is_closed and task.closed_at is not None else task.created_at
        events.append(
            {
                "sort_at": as_utc(moment),
                "timestamp": as_utc(moment).strftime("%d.%m %H:%M:%S"),
                "equipment_name": equipment_info[0] if equipment_info is not None else "—",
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
        equipment_info = equipment_map.get(measurement.equipment_id)
        if equipment_info is None:
            continue
        model, equipment_type = equipment_info
        regulation = regulations.get((equipment_type, measurement.parameter))
        if regulation is None:
            continue
        if classify_status(measurement.value, regulation) != "crit":
            continue
        events.append(
            {
                "sort_at": as_utc(measurement.measured_at),
                "timestamp": as_utc(measurement.measured_at).strftime("%d.%m %H:%M:%S"),
                "equipment_name": model,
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


@lru_cache(maxsize=16384)
def _tick_label(measured_at: datetime, tick_format: str) -> str:
    """Подпись оси X с кэшем: история переиспользует одинаковые метки времени."""
    return as_utc(measured_at).strftime(tick_format)


def _downsample(points: list, limit: int) -> list:
    """Равномерно проредить точки, сохраняя первую и последнюю."""
    if len(points) <= limit:
        return points
    step = (len(points) - 1) / (limit - 1)
    return [points[round(index * step)] for index in range(limit)]


def _chart_payload(
    db: Session,
    equipment: Equipment,
    period: str = "month",
    regulations: list[Regulation] | None = None,
) -> dict:
    """Данные графика за период: точки по каждому параметру в хронологии.

    Период — ``day`` (24 ч), ``week`` (7 дней) или ``month`` (30 дней).
    Подписи оси X зависят от периода: «HH:MM» для дня и «DD.MM» для месяца.
    Все серии читаются одним запросом (ROW_NUMBER ограничивает до
    MAX_SOURCE_POINTS на параметр по индексу) и прореживаются в Python (P1 A-04).
    """
    hours = PERIOD_HOURS.get(period, PERIOD_HOURS["month"])
    max_points = PERIOD_MAX_POINTS.get(period, PERIOD_MAX_POINTS["month"])
    tick_format = PERIOD_TICK_FORMATS.get(period, PERIOD_TICK_FORMATS["month"])
    cutoff = utcnow() - timedelta(hours=hours)

    if regulations is None:
        regulations = list(
            db.scalars(
                select(Regulation).where(Regulation.equipment_type == equipment.type)
            ).all()
        )
    regulations = sorted(
        regulations,
        key=lambda reg: (
            PARAMETER_ORDER.index(reg.parameter)
            if reg.parameter in PARAMETER_ORDER
            else len(PARAMETER_ORDER),
            reg.id,
        ),
    )
    if not regulations:
        return {}

    row_number = func.row_number().over(
        partition_by=Measurement.parameter,
        order_by=(Measurement.measured_at.desc(), Measurement.id.desc()),
    ).label("rn")
    ranked = (
        select(
            Measurement.parameter.label("parameter"),
            Measurement.value.label("value"),
            Measurement.measured_at.label("measured_at"),
            Measurement.id.label("id"),
            row_number,
        )
        .where(
            Measurement.equipment_id == equipment.id,
            Measurement.parameter.in_([reg.parameter for reg in regulations]),
            Measurement.measured_at >= cutoff,
        )
        .subquery()
    )
    rows = db.execute(
        select(
            ranked.c.parameter,
            ranked.c.value,
            ranked.c.measured_at,
        )
        .where(ranked.c.rn <= MAX_SOURCE_POINTS)
        .order_by(ranked.c.parameter, ranked.c.measured_at.asc(), ranked.c.id.asc())
    ).tuples().all()
    by_parameter: dict[str, list[tuple[float, datetime]]] = {
        reg.parameter: [] for reg in regulations
    }
    for parameter, value, measured_at in rows:
        by_parameter.setdefault(parameter, []).append((value, measured_at))

    charts: dict[str, dict] = {}
    for regulation in regulations:
        points = _downsample(by_parameter.get(regulation.parameter, []), max_points)
        charts[regulation.parameter] = {
            "label": f"{parameter_label(regulation.parameter)}, {regulation.unit}",
            "unit": regulation.unit,
            "labels": [_tick_label(measured_at, tick_format) for _value, measured_at in points],
            "values": [value for value, _measured_at in points],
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
    _ensure_same_origin(request)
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


@router.post("/dashboard/demo/step", response_class=HTMLResponse)
def demo_step_ui(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Кнопка «Следующий шаг»: один ручной шаг симулятора + cooldown."""
    return _demo_response(request, db, run_simulator_step)


@router.post("/dashboard/demo/reset", response_class=HTMLResponse)
def demo_reset_ui(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Кнопка «Сбросить демо»: очистить измерения/задачи/историю и пересеять."""
    return _demo_response(request, db, reset_demo_data)


@router.get("/equipment/{equipment_id}", response_class=HTMLResponse)
def equipment_page(
    equipment_id: int,
    request: Request,
    db: Session = Depends(get_db),
    period: Period = "month",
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
    regulations = list(
        db.scalars(
            select(Regulation).where(Regulation.equipment_type == equipment.type)
        ).all()
    )
    value_status, critical_params = equipment_status(db, equipment, regulations=regulations)
    charts = _chart_payload(db, equipment, period, regulations=regulations)

    return templates.TemplateResponse(
        request,
        "equipment.html",
        {
            "request": request,
            "title": f"{equipment.model} — карточка",
            "equipment": equipment,
            "type_label": type_label(equipment.type),
            "role_label": role_label(equipment.role),
            "passport": passport,
            "history": history,
            "status": value_status,
            "status_label": status_label(value_status),
            "status_title": status_title(value_status),
            "status_class": status_badge_class(value_status),
            "critical_params": [parameter_label(item) for item in critical_params],
            "charts": charts,
            "piston": _piston_reference(equipment),
            "period": period,
            "period_label": PERIOD_LABELS.get(period, PERIOD_LABELS["month"]),
            "has_measurements": any(series["values"] for series in charts.values()),
        },
    )


@router.get("/equipment/{equipment_id}/manual")
def equipment_manual(equipment_id: int, db: Session = Depends(get_db)) -> FileResponse:
    """Скачать PDF-руководство с Content-Disposition: attachment."""
    if db.get(Equipment, equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    passport = db.scalar(
        select(DigitalPassport).where(DigitalPassport.equipment_id == equipment_id)
    )
    if passport is None or not passport.pdf_manual_url:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manual not found")
    filename = Path(passport.pdf_manual_url).name
    path = MANUALS_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manual file not found")
    return FileResponse(path, media_type="application/pdf", filename=filename)
