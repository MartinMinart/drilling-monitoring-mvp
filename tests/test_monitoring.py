"""Тесты сервиса мониторинга: T-MON1..T-MON9."""
from datetime import date, timedelta

from sqlalchemy import inspect, select

from app.config import get_settings
from app.models import Equipment, MaintenanceTask, Measurement, Regulation
from app.models.common import utcnow
from app.models.task import (
    CLOSED_REASON_AUTO_OK,
    CLOSED_REASON_STALE_RESTART,
    PRIORITY_PLANNED,
    PRIORITY_URGENT,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_CREATED,
)
from app.services.monitoring import (
    ALLOWED_TRANSITIONS,
    check_regulations,
    classify_status,
    close_stale_tasks,
    equipment_status,
    find_regulation,
    is_critical,
    is_critical_status,
)
from app.services.seed import seed_if_empty

API_HEADERS = {"X-API-Key": get_settings().api_key}

# Пороги seed_minimal для pressure_discharge: warn 20..26.5, crit 16..28
PRESSURE_OK = 24.0
PRESSURE_WARN = 27.0
PRESSURE_CRIT = 29.5
PRESSURE_LOW_CRIT = 15.0


def _add_measurement(db, equipment_id, parameter, value, seconds_ago=0.0):
    measurement = Measurement(
        equipment_id=equipment_id,
        parameter=parameter,
        value=value,
        measured_at=utcnow() - timedelta(seconds=seconds_ago),
    )
    db.add(measurement)
    db.flush()
    return measurement


def _tasks(db, equipment_id, parameter):
    return list(
        db.scalars(
            select(MaintenanceTask).where(
                MaintenanceTask.equipment_id == equipment_id,
                MaintenanceTask.parameter == parameter,
            )
        )
    )


def _open_tasks(db, equipment_id, parameter):
    return [task for task in _tasks(db, equipment_id, parameter) if task.status != STATUS_CLOSED]


def _feed(db, equipment, parameter, value):
    measurement = _add_measurement(db, equipment.id, parameter, value)
    check_regulations(db, measurement, equipment)
    db.commit()
    return measurement


def test_classify_status_thresholds(seed_minimal):
    """T-MON0: границы ok/warn/crit."""
    pressure = seed_minimal.scalar(
        select(Regulation).where(Regulation.parameter == "pressure_discharge")
    )
    assert classify_status(PRESSURE_OK, pressure) == "ok"
    assert classify_status(PRESSURE_WARN, pressure) == "warn"
    assert classify_status(PRESSURE_CRIT, pressure) == "crit"
    assert classify_status(PRESSURE_LOW_CRIT, pressure) == "crit"

    # is_critical живёт в сервисе (SPEC 3.3), а не в модели
    assert is_critical(PRESSURE_CRIT, pressure) is True
    assert is_critical(PRESSURE_LOW_CRIT, pressure) is True
    assert is_critical(PRESSURE_WARN, pressure) is False

    # Статус светофора тоже проверяется в сервисе
    assert is_critical_status("crit") is True
    assert is_critical_status("warn") is False
    assert is_critical_status("unknown") is False


def test_pressure_discharge_thresholds_match_pump_limit(db_session):
    """T-MON0b: pressure_discharge mud_pump: 27 -> warn, 29.5 -> crit, 24 -> ok."""
    seed_if_empty(db_session)
    regulation = find_regulation(db_session, "mud_pump", "pressure_discharge")
    assert regulation is not None
    assert regulation.warn_max == 26.5
    assert regulation.crit_max == 28.0
    assert classify_status(24.0, regulation) == "ok"
    assert classify_status(27.0, regulation) == "warn"
    assert classify_status(29.5, regulation) == "crit"


def test_warn_creates_single_planned_task(db_session, seed_minimal):
    """T-MON1: warn → одна задача planned; повторный warn не плодит дубль."""
    equipment = db_session.get(Equipment, 1)

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    tasks = _open_tasks(db_session, equipment.id, "pressure_discharge")
    assert len(tasks) == 1
    assert tasks[0].priority == PRIORITY_PLANNED
    assert tasks[0].status == STATUS_CREATED

    _feed(db_session, equipment, "pressure_discharge", 27.5)
    assert len(_open_tasks(db_session, equipment.id, "pressure_discharge")) == 1


def test_warn_then_crit_escalates(db_session, seed_minimal):
    """T-MON2: warn → crit — эскалация до urgent без новой задачи."""
    equipment = db_session.get(Equipment, 1)

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_CRIT)

    tasks = _open_tasks(db_session, equipment.id, "pressure_discharge")
    assert len(tasks) == 1
    assert tasks[0].priority == PRIORITY_URGENT


def test_auto_close_after_k_ok(db_session, seed_minimal):
    """T-MON3: K подряд ok закрывают задачу с closed_reason=auto_ok."""
    equipment = db_session.get(Equipment, 1)
    k = get_settings().auto_close_k

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    for _ in range(k):
        _feed(db_session, equipment, "pressure_discharge", PRESSURE_OK)

    tasks = _tasks(db_session, equipment.id, "pressure_discharge")
    assert len(tasks) == 1
    assert tasks[0].status == STATUS_CLOSED
    assert tasks[0].closed_reason == CLOSED_REASON_AUTO_OK
    assert tasks[0].closed_at is not None


def test_hysteresis_does_not_close_without_k_consecutive_ok(db_session, seed_minimal):
    """T-MON4: чередование ok/warn не закрывает задачу."""
    equipment = db_session.get(Equipment, 1)
    k = get_settings().auto_close_k

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    for _ in range(k - 1):
        _feed(db_session, equipment, "pressure_discharge", PRESSURE_OK)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)

    tasks = _tasks(db_session, equipment.id, "pressure_discharge")
    assert len(tasks) == 1
    assert tasks[0].status != STATUS_CLOSED


def test_auto_close_needs_k_ok_even_for_planned_task(db_session, seed_minimal):
    """T-MON8: одно ok не закрывает задачу, нужно K подряд."""
    equipment = db_session.get(Equipment, 1)

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_OK)

    tasks = _tasks(db_session, equipment.id, "pressure_discharge")
    assert len(tasks) == 1
    assert tasks[0].status != STATUS_CLOSED


def test_equipment_status_unknown_without_measurements(db_session, seed_minimal):
    """T-MON5: нет измерений → unknown."""
    equipment = db_session.get(Equipment, 1)
    status, critical = equipment_status(db_session, equipment)
    assert (status, critical) == ("unknown", [])


def test_equipment_status_unknown_when_stale(db_session, seed_minimal):
    """T-MON5b: измерения старше эффективного STALE-порога → unknown."""
    equipment = db_session.get(Equipment, 1)
    stale = get_settings().stale_limit_seconds + 30

    for parameter, value in (
        ("pressure_discharge", PRESSURE_OK),
        ("temperature_bearing", 50.0),
        ("vibration", 3.0),
        ("motor_hours", 100.0),
    ):
        _add_measurement(db_session, equipment.id, parameter, value)
    db_session.commit()
    assert equipment_status(db_session, equipment) == ("ok", [])

    pressure = db_session.scalar(
        select(Measurement).where(
            Measurement.equipment_id == equipment.id,
            Measurement.parameter == "pressure_discharge",
        )
    )
    pressure.measured_at = utcnow() - timedelta(seconds=stale)
    db_session.commit()

    assert equipment_status(db_session, equipment)[0] == "unknown"


def test_equipment_status_worst_wins_and_critical_params(db_session, seed_minimal):
    """T-MON7b: crit важнее warn/unknown; critical_params перечисляет параметр."""
    equipment = db_session.get(Equipment, 1)

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_CRIT)
    _feed(db_session, equipment, "temperature_bearing", 72.0)  # warn

    status, critical = equipment_status(db_session, equipment)
    assert status == "crit"
    assert critical == ["pressure_discharge"]


def test_check_regulations_without_regulation_is_safe(db_session, seed_minimal):
    """T-MON9: нет регламента для типа оборудования — задача не создаётся."""
    odd = Equipment(
        model="Спецтехника",
        serial_no="SN-999",
        install_date=date(2025, 1, 1),
        type="top_drive",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(odd)
    db_session.flush()

    measurement = _add_measurement(db_session, odd.id, "pressure_discharge", 24.0)
    check_regulations(db_session, measurement, odd)
    db_session.commit()

    assert _tasks(db_session, odd.id, "pressure_discharge") == []


def test_task_dedup_index_exists(db_session):
    """Индекс (equipment_id, parameter, status) создаётся create_all."""
    inspector = inspect(db_session.bind)
    index_names = {index["name"] for index in inspector.get_indexes("maintenance_task")}
    assert "ix_task_eq_param_status" in index_names


def test_transitions_live_in_service():
    """ALLOWED_TRANSITIONS перенесена в сервис и доступна роутеру."""
    assert ALLOWED_TRANSITIONS[STATUS_CREATED] == {"assigned"}


def test_api_validation_errors(client, seed_minimal):
    """T-MON6: 401 без ключа, 422 на параметр, 409 на переход, 422 при from > to."""
    unauthorized = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 24.0},
    )
    assert unauthorized.status_code == 401
    assert unauthorized.headers.get("www-authenticate") == "ApiKey"

    unknown_parameter = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "давление", "value": 30.0},
        headers=API_HEADERS,
    )
    assert unknown_parameter.status_code == 422

    created = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"},
        headers=API_HEADERS,
    )
    invalid_transition = client.patch(
        f"/api/tasks/{created.json()['id']}",
        json={"status": "closed"},
        headers=API_HEADERS,
    )
    assert invalid_transition.status_code == 409

    bad_period = client.get(
        "/api/equipment/1/measurements?from=2026-12-31T00:00:00Z&to=2026-01-01T00:00:00Z"
    )
    assert bad_period.status_code == 422


def test_dashboard_status_crit_via_api(client, seed_minimal):
    """T-MON7: crit-измерение через API → crit в светофоре и critical_params."""
    created = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": PRESSURE_CRIT},
        headers=API_HEADERS,
    )
    assert created.status_code == 201
    assert created.json()["status"] == "crit"

    rows = client.get("/api/dashboard/status").json()
    row = next(item for item in rows if item["id"] == 1)
    assert row["status"] == "crit"
    assert "pressure_discharge" in row["critical_params"]


def test_auto_close_keeps_operator_comment(db_session, seed_minimal):
    """T-MON10: автозакрытие не затирает комментарий, уже написанный оператором."""
    equipment = db_session.get(Equipment, 1)
    k = get_settings().auto_close_k

    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    task = _open_tasks(db_session, equipment.id, "pressure_discharge")[0]
    task.comment = "оператор: осмотреть линию"
    db_session.commit()

    for _ in range(k):
        _feed(db_session, equipment, "pressure_discharge", PRESSURE_OK)

    db_session.refresh(task)
    assert task.status == STATUS_CLOSED
    assert task.closed_reason == CLOSED_REASON_AUTO_OK
    assert task.comment == "оператор: осмотреть линию"


def test_stale_limit_depends_on_demo_mode(monkeypatch):
    """T-MON11: в DEMO_MODE порог 300 с, в проде — STALE_SECONDS (60)."""
    settings = get_settings()

    monkeypatch.setattr(settings, "demo_mode", True)
    assert settings.demo_stale_seconds == 300
    assert settings.stale_limit_seconds == settings.demo_stale_seconds

    monkeypatch.setattr(settings, "demo_mode", False)
    assert settings.stale_limit_seconds == settings.stale_seconds == 60


def test_close_stale_tasks_closes_old_task(db_session, seed_minimal):
    """T-MON12: задача с устаревшим измерением закрывается при рестарте."""
    equipment = db_session.get(Equipment, 1)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    task = _open_tasks(db_session, equipment.id, "pressure_discharge")[0]

    stale = get_settings().stale_limit_seconds + 30
    for measurement in db_session.scalars(select(Measurement)).all():
        measurement.measured_at = utcnow() - timedelta(seconds=stale)
    db_session.commit()

    closed = close_stale_tasks(db_session)
    db_session.commit()

    assert closed == 1
    db_session.refresh(task)
    assert task.status == STATUS_CANCELLED
    assert task.closed_reason == CLOSED_REASON_STALE_RESTART
    assert task.closed_at is not None
    assert task.comment == "закрыто при рестарте: данные устарели"


def test_close_stale_tasks_keeps_fresh_task(db_session, seed_minimal):
    """T-MON13: свежие измерения — задача остаётся открытой."""
    equipment = db_session.get(Equipment, 1)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)

    assert close_stale_tasks(db_session) == 0
    task = _open_tasks(db_session, equipment.id, "pressure_discharge")[0]
    assert task.status != STATUS_CANCELLED


def test_close_stale_tasks_keeps_existing_comment(db_session, seed_minimal):
    """T-MON14: комментарий оператора не затирается при stale-закрытии."""
    equipment = db_session.get(Equipment, 1)
    _feed(db_session, equipment, "pressure_discharge", PRESSURE_WARN)
    task = _open_tasks(db_session, equipment.id, "pressure_discharge")[0]
    task.comment = "оператор: проверить линию"
    db_session.commit()

    stale = get_settings().stale_limit_seconds + 30
    for measurement in db_session.scalars(select(Measurement)).all():
        measurement.measured_at = utcnow() - timedelta(seconds=stale)
    db_session.commit()

    assert close_stale_tasks(db_session) == 1
    db_session.refresh(task)
    assert task.comment == "оператор: проверить линию"
