"""Сервис мониторинга: пороги, дедупликация задач, эскалация, автозакрытие.

Здесь и только здесь живут is_critical/classify_status/check_regulations
(SPEC 3.3-3.4). Модели и роутеры правил не содержат.
"""
import logging
from datetime import timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Equipment, MaintenanceTask, Measurement, Regulation
from app.models.common import as_utc, utcnow
from app.models.event import (
    ACTIVITY_AUTO_CLOSED,
    ACTIVITY_CANCELLED,
    ACTIVITY_CREATED,
    ACTIVITY_ESCALATED,
)
from app.models.task import (
    CLOSED_REASON_AUTO_OK,
    CLOSED_REASON_STALE_RESTART,
    OPEN_TASK_STATUSES,
    PRIORITY_PLANNED,
    PRIORITY_URGENT,
    STATUS_ASSIGNED,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_CREATED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
)
from app.services.event_log import log_status_event, log_task_event

logger = logging.getLogger(__name__)

# Пользовательская машина состояний; автозакрытие идёт отдельным путём
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    STATUS_CREATED: {STATUS_ASSIGNED},
    STATUS_ASSIGNED: {STATUS_IN_PROGRESS},
    STATUS_IN_PROGRESS: {STATUS_DONE, STATUS_CANCELLED},
    STATUS_DONE: {STATUS_CLOSED},
}

# Порядок светофора для сортировки дашборда: crit → warn → unknown → ok
STATUS_RANK = {"crit": 0, "warn": 1, "unknown": 2, "ok": 3}


def find_regulation(db: Session, equipment_type: str, parameter: str) -> Regulation | None:
    """Регламент по типу оборудования и коду параметра."""
    return db.scalar(
        select(Regulation).where(
            Regulation.equipment_type == equipment_type,
            Regulation.parameter == parameter,
        )
    )


def is_critical_status(status: str) -> bool:
    """Критичен ли статус светофора (для маппинга и агрегации)."""
    return status == "crit"


def is_critical(value: float, regulation: Regulation) -> bool:
    """Значение вышло за crit-порог (SPEC 3.3). Пороги min могут быть None."""
    if regulation.crit_min is not None and value < regulation.crit_min:
        return True
    if regulation.crit_max is not None and value > regulation.crit_max:
        return True
    return False


def classify_status(value: float, regulation: Regulation) -> str:
    """Статус одного значения: ok | warn | crit (пороги min могут быть None)."""
    if is_critical(value, regulation):
        return "crit"
    if regulation.warn_min is not None and value < regulation.warn_min:
        return "warn"
    if regulation.warn_max is not None and value > regulation.warn_max:
        return "warn"
    return "ok"


def latest_measurement(db: Session, equipment_id: int, parameter: str) -> Measurement | None:
    """Последнее измерение по паре (оборудование, параметр)."""
    return db.scalar(
        select(Measurement)
        .where(
            Measurement.equipment_id == equipment_id,
            Measurement.parameter == parameter,
        )
        .order_by(Measurement.measured_at.desc(), Measurement.id.desc())
        .limit(1)
    )


def latest_measurements(
    db: Session,
    equipment_id: int,
    max_age_seconds: int | None = None,
) -> dict[str, dict]:
    """Последние свежие измерения по всем параметрам оборудования — одним запросом.

    Фильтр ``measured_at >= now - max_age`` отсекает устаревшую историю до
    оконного ранжирования и использует индекс
    ``(equipment_id, parameter, measured_at)`` (P1 A-04). ROW_NUMBER() оставляет
    по одной свежей строке на параметр; параметры без свежих данных отсутствуют.
    """
    if max_age_seconds is None:
        max_age_seconds = get_settings().stale_limit_seconds
    cutoff = utcnow() - timedelta(seconds=max_age_seconds)
    row_number = func.row_number().over(
        partition_by=Measurement.parameter,
        order_by=(Measurement.measured_at.desc(), Measurement.id.desc()),
    ).label("rn")
    ranked = (
        select(
            Measurement.parameter.label("parameter"),
            Measurement.value.label("value"),
            Measurement.measured_at.label("measured_at"),
            row_number,
        )
        .where(
            Measurement.equipment_id == equipment_id,
            Measurement.measured_at >= cutoff,
        )
        .subquery()
    )
    rows = db.execute(
        select(ranked.c.parameter, ranked.c.value, ranked.c.measured_at).where(
            ranked.c.rn == 1
        )
    )
    return {
        row.parameter: {"value": row.value, "measured_at": row.measured_at}
        for row in rows
    }


def _status_from_latest(
    regulations: list[Regulation],
    latest: dict[str, dict],
) -> tuple[str, list[str]]:
    """Светофор по уже загруженным регламентам и свежим последним значениям."""
    if not regulations:
        return "unknown", []
    statuses: list[tuple[str, str]] = []
    for regulation in regulations:
        measurement = latest.get(regulation.parameter)
        if measurement is None:
            statuses.append((regulation.parameter, "unknown"))
            continue
        statuses.append(
            (regulation.parameter, classify_status(measurement["value"], regulation))
        )
    critical_params = sorted(
        parameter for parameter, value_status in statuses if value_status == "crit"
    )
    for candidate in ("crit", "warn", "unknown"):
        if any(value_status == candidate for _, value_status in statuses):
            return candidate, critical_params
    return "ok", critical_params


def equipment_status(
    db: Session,
    equipment: Equipment,
    regulations: list[Regulation] | None = None,
) -> tuple[str, list[str]]:
    """Светофор оборудования: худший статус параметров + список crit-параметров."""
    if regulations is None:
        regulations = list(
            db.scalars(
                select(Regulation).where(Regulation.equipment_type == equipment.type)
            ).all()
        )
    if not regulations:
        return "unknown", []
    latest = latest_measurements(db, equipment.id)
    return _status_from_latest(regulations, latest)


def equipment_statuses(
    db: Session,
    equipments: list[Equipment],
) -> dict[int, tuple[str, list[str]]]:
    """Статусы светофора пачкой: 1 запрос регламентов + 1 запрос измерений.

    Устраняет N+1 в списках оборудования, светофоре API и таблице дашборда
    (P1 A-04): число запросов не зависит от количества единиц.
    """
    items = list(equipments)
    if not items:
        return {}
    types = {item.type for item in items}
    regulations = list(
        db.scalars(select(Regulation).where(Regulation.equipment_type.in_(types))).all()
    )
    by_type: dict[str, list[Regulation]] = {equipment_type: [] for equipment_type in types}
    for regulation in regulations:
        by_type.setdefault(regulation.equipment_type, []).append(regulation)

    latest_by_equipment: dict[int, dict[str, dict]] = {item.id: {} for item in items}
    if regulations:
        cutoff = utcnow() - timedelta(seconds=get_settings().stale_limit_seconds)
        row_number = func.row_number().over(
            partition_by=(Measurement.equipment_id, Measurement.parameter),
            order_by=(Measurement.measured_at.desc(), Measurement.id.desc()),
        ).label("rn")
        ranked = (
            select(
                Measurement.equipment_id.label("equipment_id"),
                Measurement.parameter.label("parameter"),
                Measurement.value.label("value"),
                Measurement.measured_at.label("measured_at"),
                row_number,
            )
            .where(
                Measurement.equipment_id.in_([item.id for item in items]),
                Measurement.measured_at >= cutoff,
            )
            .subquery()
        )
        rows = db.execute(
            select(
                ranked.c.equipment_id,
                ranked.c.parameter,
                ranked.c.value,
                ranked.c.measured_at,
            ).where(ranked.c.rn == 1)
        )
        for row in rows:
            latest_by_equipment.setdefault(row.equipment_id, {})[row.parameter] = {
                "value": row.value,
                "measured_at": row.measured_at,
            }

    return {
        item.id: _status_from_latest(
            by_type.get(item.type, []), latest_by_equipment.get(item.id, {})
        )
        for item in items
    }


def open_task(db: Session, equipment_id: int, parameter: str) -> MaintenanceTask | None:
    """Открытая задача на пару (оборудование, параметр), если есть."""
    return db.scalar(
        select(MaintenanceTask)
        .where(
            MaintenanceTask.equipment_id == equipment_id,
            MaintenanceTask.parameter == parameter,
            MaintenanceTask.status.in_(OPEN_TASK_STATUSES),
        )
        .order_by(MaintenanceTask.id)
        .limit(1)
    )


def _last_k_are_ok(
    db: Session,
    equipment_id: int,
    parameter: str,
    regulation: Regulation,
    k: int,
) -> bool:
    """Проверить, что K последних измерений подряд — ok (гистерезис)."""
    if k <= 0:
        return False
    measurements = db.scalars(
        select(Measurement)
        .where(
            Measurement.equipment_id == equipment_id,
            Measurement.parameter == parameter,
        )
        .order_by(Measurement.measured_at.desc(), Measurement.id.desc())
        .limit(k)
    ).all()
    if len(measurements) < k:
        return False
    return all(
        classify_status(measurement.value, regulation) == "ok"
        for measurement in measurements
    )


def _create_task(
    db: Session,
    equipment: Equipment,
    regulation: Regulation,
    priority: str,
) -> MaintenanceTask | None:
    """Создать открытую задачу по регламенту.

    Гонка (параллельный запрос уже создал открытую задачу) ловится частичным
    уникальным индексом: откатываем savepoint и возвращаем None, чтобы
    вызывающий код использовал существующую задачу.
    """
    try:
        with db.begin_nested():
            task = MaintenanceTask(
                equipment_id=equipment.id,
                parameter=regulation.parameter,
                type=regulation.action,
                priority=priority,
                status=STATUS_CREATED,
            )
            db.add(task)
            db.flush()
            log_task_event(db, task, ACTIVITY_CREATED, details=f"priority={priority}")
    except IntegrityError:
        logger.info(
            "Гонка создания задачи equipment=%s parameter=%s — используем существующую",
            equipment.id,
            regulation.parameter,
        )
        return None
    logger.info(
        "Создана задача equipment=%s parameter=%s priority=%s",
        equipment.id,
        regulation.parameter,
        priority,
    )
    return task


def _auto_close(db: Session, task: MaintenanceTask) -> None:
    """Автозакрытие после K подряд ok — отдельный путь, не через машину переходов."""
    task.status = STATUS_CLOSED
    task.closed_at = utcnow()
    task.closed_reason = CLOSED_REASON_AUTO_OK
    if not task.comment:
        task.comment = "автозакрытие: параметр в норме"
    log_task_event(db, task, ACTIVITY_AUTO_CLOSED, details="closed_reason=auto_ok")
    logger.info(
        "Автозакрытие задачи id=%s equipment=%s parameter=%s",
        task.id,
        task.equipment_id,
        task.parameter,
    )


def _previous_measurement(db: Session, measurement: Measurement) -> Measurement | None:
    """Предыдущее по времени измерение для той же пары (оборудование, параметр)."""
    query = select(Measurement).where(
        Measurement.equipment_id == measurement.equipment_id,
        Measurement.parameter == measurement.parameter,
    )
    if measurement.id is not None:
        query = query.where(Measurement.id != measurement.id)
    return db.scalar(
        query.where(
            or_(
                Measurement.measured_at < measurement.measured_at,
                and_(
                    Measurement.measured_at == measurement.measured_at,
                    Measurement.id < measurement.id,
                ),
            )
        )
        .order_by(Measurement.measured_at.desc(), Measurement.id.desc())
        .limit(1)
    )


def check_regulations(db: Session, measurement: Measurement, equipment: Equipment) -> None:
    """Реакция на новое измерение: дедупликация, эскалация, автозакрытие.

    Сессию не коммитит — это делает вызывающий код.
    """
    regulation = find_regulation(db, equipment.type, measurement.parameter)
    if regulation is None:
        logger.warning(
            "Нет регламента: equipment_type=%s parameter=%s — статус unknown",
            equipment.type,
            measurement.parameter,
        )
        return

    value_status = classify_status(measurement.value, regulation)
    previous = _previous_measurement(db, measurement)
    previous_status = (
        "unknown" if previous is None else classify_status(previous.value, regulation)
    )
    if value_status != previous_status:
        log_status_event(
            db,
            equipment_id=equipment.id,
            parameter=measurement.parameter,
            status_value=value_status,
            ts=measurement.measured_at,
            details=f"{previous_status}->{value_status}",
        )
    task = open_task(db, equipment.id, measurement.parameter)

    if value_status == "ok":
        if task is not None and _last_k_are_ok(
            db,
            equipment.id,
            measurement.parameter,
            regulation,
            get_settings().auto_close_k,
        ):
            _auto_close(db, task)
        return

    if value_status == "warn":
        if task is None:
            task = _create_task(db, equipment, regulation, PRIORITY_PLANNED)
            if task is None:
                task = open_task(db, equipment.id, measurement.parameter)
        if task is not None and task.priority == PRIORITY_URGENT:
            logger.info("Задача id=%s уже urgent — приоритет не понижаем", task.id)
        return

    # crit
    if task is None:
        task = _create_task(db, equipment, regulation, PRIORITY_URGENT)
        if task is None:
            task = open_task(db, equipment.id, measurement.parameter)
    if task is not None and task.priority != PRIORITY_URGENT:
        task.priority = PRIORITY_URGENT
        log_task_event(
            db,
            task,
            ACTIVITY_ESCALATED,
            details="planned -> urgent",
        )
        logger.info("Эскалация задачи id=%s: planned -> urgent", task.id)


def close_stale_tasks(db: Session) -> int:
    """Закрыть открытые задачи, чьи измерения устарели (после рестарта).

    Задачи без измерений не трогаем: неизвестно, устарели данные или их не было.
    Сессию не коммитит — это делает вызывающий код (lifespan/скрипт).
    """
    settings = get_settings()
    max_age = timedelta(seconds=settings.stale_limit_seconds)
    now = utcnow()

    tasks = db.scalars(
        select(MaintenanceTask).where(MaintenanceTask.status.in_(OPEN_TASK_STATUSES))
    ).all()

    closed = 0
    for task in tasks:
        measurement = latest_measurement(db, task.equipment_id, task.parameter)
        if measurement is None:
            continue
        if now - as_utc(measurement.measured_at) <= max_age:
            continue

        task.status = STATUS_CANCELLED
        task.closed_at = now
        task.closed_reason = CLOSED_REASON_STALE_RESTART
        if not task.comment:
            task.comment = "закрыто при рестарте: данные устарели"
        log_task_event(
            db,
            task,
            ACTIVITY_CANCELLED,
            details=f"closed_reason={CLOSED_REASON_STALE_RESTART}",
        )
        closed += 1
        logger.info(
            "Задача id=%s закрыта при рестарте: equipment=%s parameter=%s "
            "(последнее измерение старше %s с)",
            task.id,
            task.equipment_id,
            task.parameter,
            max_age.total_seconds(),
        )
    return closed
