"""Тесты целостности БД (P1 A-03): FK, каскады, уникальность открытой задачи."""
from datetime import date

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.models import (
    DigitalPassport,
    Equipment,
    MaintenanceHistory,
    MaintenanceTask,
    Measurement,
    TaskEvent,
)
from app.models.common import utcnow
from app.models.task import (
    OPEN_TASK_STATUSES,
    PRIORITY_PLANNED,
    STATUS_CANCELLED,
    STATUS_CLOSED,
    STATUS_CREATED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
)

API_HEADERS = {"X-API-Key": get_settings().api_key}


def test_fixture_engine_enables_foreign_keys(db_session):
    """T-INT1: тестовый движок работает с включёнными FK."""
    assert int(db_session.execute(text("PRAGMA foreign_keys")).scalar()) == 1


def test_foreign_key_rejects_orphan_measurement(db_session):
    """T-INT2: измерение без оборудования отклоняется на уровне БД."""
    db_session.add(
        Measurement(
            equipment_id=999,
            parameter="vibration",
            value=3.0,
            measured_at=utcnow(),
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_deleting_equipment_cascades_children(db_session, seed_minimal):
    """T-INT3: удаление оборудования каскадно чистит измерения, задачи, события и паспорт."""
    db_session.add(
        Measurement(
            equipment_id=1,
            parameter="pressure_discharge",
            value=24.0,
            measured_at=utcnow(),
        )
    )
    task = MaintenanceTask(
        equipment_id=1,
        parameter="pressure_discharge",
        type="Проверить",
        priority=PRIORITY_PLANNED,
        status=STATUS_CREATED,
    )
    db_session.add(task)
    db_session.flush()
    db_session.add(
        TaskEvent(task_id=task.id, activity="created", ts=utcnow(), actor="test")
    )
    db_session.add(
        MaintenanceHistory(
            equipment_id=1,
            date=date(2025, 1, 1),
            type="ТО",
            comment=None,
        )
    )
    db_session.commit()

    db_session.execute(delete(Equipment).where(Equipment.id == 1))
    db_session.commit()

    assert db_session.get(Equipment, 1) is None
    assert db_session.scalars(select(Measurement)).all() == []
    assert db_session.scalars(select(MaintenanceTask)).all() == []
    assert db_session.scalars(select(TaskEvent)).all() == []
    assert db_session.scalars(select(MaintenanceHistory)).all() == []
    assert db_session.scalars(select(DigitalPassport)).all() != []
    assert all(
        passport.equipment_id != 1
        for passport in db_session.scalars(select(DigitalPassport)).all()
    )
    assert db_session.get(Equipment, 2) is not None


@pytest.mark.parametrize(
    "task_status",
    [STATUS_CREATED, "assigned", STATUS_IN_PROGRESS, STATUS_DONE],
)
def test_open_task_unique_index_blocks_duplicate(db_session, seed_minimal, task_status):
    """T-INT4: две открытые задачи на одну пару (equipment_id, parameter) невозможны."""
    db_session.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure_discharge",
            type="Проверить",
            priority=PRIORITY_PLANNED,
            status=task_status,
        )
    )
    db_session.flush()
    db_session.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure_discharge",
            type="Повторная проверка",
            priority=PRIORITY_PLANNED,
            status=task_status,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


@pytest.mark.parametrize("task_status", [STATUS_CLOSED, STATUS_CANCELLED])
def test_closed_tasks_allow_duplicates_and_new_open(db_session, seed_minimal, task_status):
    """T-INT5: закрытые/отменённые дубли разрешены, новая открытая после закрытой — тоже."""
    for _ in range(2):
        db_session.add(
            MaintenanceTask(
                equipment_id=1,
                parameter="pressure_discharge",
                type="Проверить",
                priority=PRIORITY_PLANNED,
                status=task_status,
            )
        )
    db_session.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure_discharge",
            type="Новая проверка",
            priority=PRIORITY_PLANNED,
            status=STATUS_CREATED,
        )
    )
    db_session.commit()

    rows = db_session.scalars(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    ).all()
    assert len(rows) == 3


def test_open_task_statuses_moved_and_reexported():
    """T-INT6: OPEN_TASK_STATUSES — в модели задач и реэкспортируется из monitoring."""
    from app.services import monitoring

    assert OPEN_TASK_STATUSES == ("created", "assigned", "in_progress", "done")
    assert monitoring.OPEN_TASK_STATUSES is OPEN_TASK_STATUSES


def test_manual_task_duplicate_open_returns_409(client, db_session, seed_minimal):
    """T-INT7: POST /api/tasks с существующей открытой задачей → 409, дубль не создан."""
    payload = {"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"}
    first = client.post("/api/tasks", json=payload, headers=API_HEADERS)
    assert first.status_code == 201

    duplicate = client.post("/api/tasks", json=payload, headers=API_HEADERS)
    assert duplicate.status_code == 409

    tasks = db_session.scalars(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    ).all()
    assert len(tasks) == 1


def test_manual_task_race_returns_409(client, db_session, seed_minimal, monkeypatch):
    """T-INT8: гонка на POST /api/tasks (IntegrityError) → 409 без 500."""
    from app.api import tasks as tasks_api

    db_session.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure_discharge",
            type="Проверить",
            priority=PRIORITY_PLANNED,
            status=STATUS_CREATED,
        )
    )
    db_session.commit()
    monkeypatch.setattr(
        tasks_api, "open_task", lambda db, equipment_id, parameter: None
    )

    response = client.post(
        "/api/tasks",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"},
        headers=API_HEADERS,
    )
    assert response.status_code == 409
    tasks = db_session.scalars(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    ).all()
    assert len(tasks) == 1


def test_manual_task_allowed_after_previous_closed(client, seed_minimal):
    """T-INT9: после закрытия задачи новую открытую на ту же пару создать можно."""
    payload = {"equipment_id": 1, "parameter": "pressure_discharge", "type": "Проверить"}
    task = client.post("/api/tasks", json=payload, headers=API_HEADERS).json()
    for next_status in ("assigned", "in_progress", "done", "closed"):
        patched = client.patch(
            f"/api/tasks/{task['id']}",
            json={"status": next_status},
            headers=API_HEADERS,
        )
        assert patched.status_code == 200, next_status

    again = client.post("/api/tasks", json=payload, headers=API_HEADERS)
    assert again.status_code == 201
    assert again.json()["id"] != task["id"]


def test_check_regulations_handles_race_on_task_create(db_session, seed_minimal, monkeypatch):
    """T-INT10: гонка в check_regulations не роняет запрос и эскалирует существующую задачу."""
    from app.services import monitoring

    equipment = db_session.get(Equipment, 1)
    existing = MaintenanceTask(
        equipment_id=1,
        parameter="pressure_discharge",
        type="Проверить",
        priority=PRIORITY_PLANNED,
        status=STATUS_CREATED,
    )
    db_session.add(existing)
    db_session.commit()

    real_open_task = monitoring.open_task
    calls = {"count": 0}

    def flaky_open_task(db, equipment_id, parameter):
        calls["count"] += 1
        if calls["count"] == 1:
            return None  # имитация гонки: задачу не увидели перед INSERT
        return real_open_task(db, equipment_id, parameter)

    monkeypatch.setattr(monitoring, "open_task", flaky_open_task)
    measurement = Measurement(
        equipment_id=1,
        parameter="pressure_discharge",
        value=34.0,
        measured_at=utcnow(),
    )
    db_session.add(measurement)
    db_session.flush()
    monitoring.check_regulations(db_session, measurement, equipment)
    db_session.commit()

    tasks = db_session.scalars(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    ).all()
    assert len(tasks) == 1
    assert tasks[0].priority == "urgent"
    assert calls["count"] >= 2
