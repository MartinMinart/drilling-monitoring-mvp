"""Тесты process mining и журнала событий задач: T-P1..T-P10."""
import csv
import io
from datetime import timedelta

from sqlalchemy import select

from app.config import get_settings
from app.models import Equipment, MaintenanceTask, Measurement, StatusEvent, TaskEvent
from app.models.common import as_utc, utcnow
from app.services.monitoring import check_regulations
from app.services.process_analytics import (
    auto_close_share,
    escalation_count,
    mttr_minutes,
    open_overdue,
    process_map,
)

API_HEADERS = {"X-API-Key": get_settings().api_key}


def _closed_task(
    db, duration_minutes, closed_reason="manual", equipment_id=1, parameter="pressure_discharge"
):
    """Закрытая задача с заданной длительностью жизни (created_at -> closed_at)."""
    now = utcnow()
    closed_at = now - timedelta(minutes=5)
    created_at = closed_at - timedelta(minutes=duration_minutes)
    task = MaintenanceTask(
        equipment_id=equipment_id,
        parameter=parameter,
        type="Проверка",
        priority="planned",
        status="closed",
        closed_reason=closed_reason,
        created_at=created_at,
        closed_at=closed_at,
    )
    db.add(task)
    db.flush()
    return task


def _open_task(db, created_minutes_ago=5, equipment_id=1, parameter="temperature_bearing"):
    task = MaintenanceTask(
        equipment_id=equipment_id,
        parameter=parameter,
        type="Проверка",
        priority="planned",
        status="created",
        created_at=utcnow() - timedelta(minutes=created_minutes_ago),
    )
    db.add(task)
    db.flush()
    return task


def _event(db, task, activity, minutes_after_created, actor="system"):
    db.add(
        TaskEvent(
            task_id=task.id,
            ts=as_utc(task.created_at) + timedelta(minutes=minutes_after_created),
            activity=activity,
            actor=actor,
        )
    )


def test_mttr_is_median_of_closed_tasks(db_session, seed_minimal):
    """T-P1: MTTR — медиана (closed_at - created_at) по закрытым задачам."""
    _closed_task(db_session, 10)
    _closed_task(db_session, 20)
    _closed_task(db_session, 60)
    _open_task(db_session, created_minutes_ago=500)
    db_session.commit()

    assert mttr_minutes(db_session) == 20.0


def test_auto_close_share(db_session, seed_minimal):
    """T-P2: доля закрытых задач с closed_reason=auto_ok."""
    _closed_task(db_session, 10, closed_reason="auto_ok")
    _closed_task(db_session, 12, closed_reason="auto_ok")
    _closed_task(db_session, 15, closed_reason="manual")
    _closed_task(db_session, 18, closed_reason="manual")
    db_session.commit()

    assert auto_close_share(db_session) == 0.5


def test_escalation_count_from_task_events(db_session, seed_minimal):
    """T-P3: число эскалаций warn->crit по task_events."""
    first = _open_task(db_session, parameter="pressure_discharge")
    second = _open_task(db_session, parameter="vibration")
    _event(db_session, first, "created", 0)
    _event(db_session, first, "escalated_warn_to_crit", 1)
    _event(db_session, second, "created", 0)
    _event(db_session, second, "escalated_warn_to_crit", 2)
    db_session.commit()

    assert escalation_count(db_session) == 2


def test_open_overdue_counts_only_open_and_old(db_session, seed_minimal):
    """T-P4: просроченные — только открытые задачи старше N минут."""
    _open_task(db_session, created_minutes_ago=90, parameter="pressure_discharge")
    _open_task(db_session, created_minutes_ago=5, parameter="temperature_bearing")
    _closed_task(db_session, 120, parameter="vibration")
    db_session.commit()

    assert open_overdue(db_session, minutes=60) == 1


def test_process_map_transitions_and_median(db_session, seed_minimal):
    """T-P5: карта переходов activity_from -> activity_to, count, median_min."""
    first = _open_task(db_session, parameter="pressure_discharge")
    _event(db_session, first, "created", 0)
    _event(db_session, first, "assigned", 5)
    _event(db_session, first, "in_progress", 10)
    _event(db_session, first, "closed", 15)

    second = _open_task(db_session, parameter="vibration")
    _event(db_session, second, "created", 0)
    _event(db_session, second, "closed", 20)
    db_session.commit()

    transitions = {
        (item["activity_from"], item["activity_to"]): item for item in process_map(db_session)
    }
    assert transitions[("created", "assigned")]["count"] == 1
    assert transitions[("created", "assigned")]["median_minutes"] == 5.0
    assert transitions[("in_progress", "closed")]["median_minutes"] == 5.0
    assert transitions[("created", "closed")]["median_minutes"] == 20.0


def test_process_summary_api(client, db_session, seed_minimal):
    """T-P6: GET /api/process/summary -> 200 и поля сводки."""
    task = _closed_task(db_session, 30, closed_reason="auto_ok")
    _event(db_session, task, "created", 0)
    _event(db_session, task, "auto_closed", 30)
    db_session.commit()

    response = client.get("/api/process/summary")
    assert response.status_code == 200
    data = response.json()
    for key in (
        "mttr_minutes",
        "auto_close_share",
        "escalation_count",
        "open_overdue",
        "top_transitions",
    ):
        assert key in data
    assert data["mttr_minutes"] == 30.0
    assert data["auto_close_share"] == 1.0
    assert data["escalation_count"] == 0
    assert data["top_transitions"]


def test_process_export_csv(client, db_session, seed_minimal):
    """T-P7: GET /api/process/export.csv -> text/csv с заголовком и событиями."""
    task = _open_task(db_session, parameter="pressure_discharge")
    _event(db_session, task, "created", 0)
    _event(db_session, task, "assigned", 1)
    db_session.commit()

    response = client.get("/api/process/export.csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[0] == [
        "case_id",
        "activity",
        "timestamp",
        "task_id",
        "equipment_id",
        "parameter",
    ]
    assert len(rows) >= 3
    body_rows = rows[1:]
    assert {row[1] for row in body_rows} == {"created", "assigned"}
    assert body_rows[0][3] == str(task.id)
    assert body_rows[0][4] == "1"
    assert body_rows[0][5] == "pressure_discharge"


def test_dashboard_contains_process_card(client, seed_minimal):
    """T-P8: /dashboard содержит блок «Процесс ТО»."""
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "Процесс ТО" in response.text

    fragment = client.get("/dashboard/process")
    assert fragment.status_code == 200
    assert "Процесс ТО" in fragment.text


def test_monitoring_logs_created_escalation_and_auto_close(client, db_session, seed_minimal):
    """T-P9: monitoring пишет created, escalated_warn_to_crit и auto_closed."""
    warn = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 27.0},
        headers=API_HEADERS,
    )
    assert warn.status_code == 201
    crit = client.post(
        "/api/measurements",
        json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 29.5},
        headers=API_HEADERS,
    )
    assert crit.status_code == 201
    for _ in range(get_settings().auto_close_k):
        ok = client.post(
            "/api/measurements",
            json={"equipment_id": 1, "parameter": "pressure_discharge", "value": 24.0},
            headers=API_HEADERS,
        )
        assert ok.status_code == 201

    task = db_session.scalar(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    )
    events = list(
        db_session.scalars(
            select(TaskEvent).where(TaskEvent.task_id == task.id).order_by(TaskEvent.id)
        )
    )
    activities = [event.activity for event in events]
    assert "created" in activities
    assert "escalated_warn_to_crit" in activities
    assert "auto_closed" in activities


def test_three_crit_measurements_log_single_status_transition(db_session, seed_minimal):
    """T-P11: три crit подряд: одно событие перехода в crit, статус раньше задачи."""
    equipment = db_session.get(Equipment, 1)
    for _ in range(3):
        measurement = Measurement(
            equipment_id=equipment.id,
            parameter="pressure_discharge",
            value=29.5,
            measured_at=utcnow(),
        )
        db_session.add(measurement)
        db_session.flush()
        check_regulations(db_session, measurement, equipment)
        db_session.commit()

    crit_events = list(
        db_session.scalars(
            select(StatusEvent)
            .where(
                StatusEvent.equipment_id == equipment.id,
                StatusEvent.parameter == "pressure_discharge",
                StatusEvent.status == "crit",
            )
            .order_by(StatusEvent.id)
        )
    )
    assert len(crit_events) == 1

    tasks = list(
        db_session.scalars(
            select(MaintenanceTask).where(
                MaintenanceTask.equipment_id == equipment.id,
                MaintenanceTask.parameter == "pressure_discharge",
            )
        )
    )
    assert len(tasks) == 1
    created_event = db_session.scalar(
        select(TaskEvent).where(
            TaskEvent.task_id == tasks[0].id,
            TaskEvent.activity == "created",
        )
    )
    assert created_event is not None
    assert as_utc(crit_events[0].ts) <= as_utc(created_event.ts)

    # Событие статуса пишется только при переходе: повторный ok не даёт дубля.
    for _ in range(2):
        measurement = Measurement(
            equipment_id=equipment.id,
            parameter="pressure_discharge",
            value=24.0,
            measured_at=utcnow(),
        )
        db_session.add(measurement)
        db_session.flush()
        check_regulations(db_session, measurement, equipment)
        db_session.commit()
    statuses = list(
        db_session.scalars(
            select(StatusEvent.status)
            .where(
                StatusEvent.equipment_id == equipment.id,
                StatusEvent.parameter == "pressure_discharge",
            )
            .order_by(StatusEvent.id)
        )
    )
    assert statuses == ["crit", "ok"]


def test_patch_task_logs_status_events(client, db_session, seed_minimal):
    """T-P10: PATCH /api/tasks пишет события статусов с actor=api."""
    created = client.post(
        "/api/tasks",
        json={
            "equipment_id": 1,
            "parameter": "vibration",
            "type": "Проверить подшипники",
            "priority": "planned",
        },
        headers=API_HEADERS,
    )
    assert created.status_code == 201
    task_id = created.json()["id"]
    for next_status in ("assigned", "in_progress", "done", "closed"):
        response = client.patch(
            f"/api/tasks/{task_id}",
            json={"status": next_status},
            headers=API_HEADERS,
        )
        assert response.status_code == 200

    events = list(
        db_session.scalars(
            select(TaskEvent).where(TaskEvent.task_id == task_id).order_by(TaskEvent.id)
        )
    )
    assert [event.activity for event in events] == [
        "created",
        "assigned",
        "in_progress",
        "done",
        "closed",
    ]
    assert all(event.actor == "api" for event in events)
