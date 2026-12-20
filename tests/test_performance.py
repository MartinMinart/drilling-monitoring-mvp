"""Тесты производительности (P1 A-04): query count и свежесть latest_measurements."""
from datetime import date, timedelta

from sqlalchemy import event, inspect

from app.config import get_settings
from app.models import Equipment, MaintenanceTask, Measurement
from app.models.common import utcnow
from app.services.monitoring import latest_measurements


def _measure(db_session, client, path):
    """GET через TestClient с подсчётом SQL-запросов (свежий identity map)."""
    db_session.expunge_all()
    engine = db_session.get_bind()
    statements: list[str] = []

    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        response = client.get(path)
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    return response, len(statements)


def _add_equipment(db_session, count):
    for index in range(count):
        db_session.add(
            Equipment(
                model=f"Доп. насос {index + 1}",
                serial_no=f"SN-EXTRA-{index + 1}",
                install_date=date(2025, 1, 1),
                type="mud_pump",
                role="main",
                rig_id=1,
                site="БУ Северная-7",
            )
        )
    db_session.commit()


def _add_measurements(db_session, equipment_id, count):
    now = utcnow()
    rows = []
    for index in range(count):
        parameter = (
            "pressure_discharge",
            "temperature_bearing",
            "vibration",
            "motor_hours",
        )[index % 4]
        rows.append(
            Measurement(
                equipment_id=equipment_id,
                parameter=parameter,
                value=24.0,
                measured_at=now - timedelta(minutes=index + 1),
            )
        )
    db_session.add_all(rows)
    db_session.commit()


def test_measurement_composite_index_exists(db_session):
    """T-PERF1: индекс (equipment_id, parameter, measured_at) создаётся create_all."""
    inspector = inspect(db_session.bind)
    index_names = {index["name"] for index in inspector.get_indexes("measurement")}
    assert "ix_measurement_eq_param_time" in index_names


def test_latest_measurements_ignores_stale_rows(db_session, seed_minimal):
    """T-PERF2: latest_measurements отсекает устаревшие строки до ранжирования."""
    equipment = db_session.get(Equipment, 1)
    now = utcnow()
    stale_age = get_settings().stale_limit_seconds + 60
    db_session.add_all(
        [
            Measurement(
                equipment_id=equipment.id,
                parameter="pressure_discharge",
                value=24.0,
                measured_at=now,
            ),
            Measurement(
                equipment_id=equipment.id,
                parameter="temperature_bearing",
                value=50.0,
                measured_at=now - timedelta(seconds=stale_age),
            ),
        ]
    )
    db_session.commit()

    latest = latest_measurements(db_session, equipment.id)
    assert "pressure_discharge" in latest
    assert "temperature_bearing" not in latest


def test_dashboard_table_query_count_constant(client, db_session, seed_minimal):
    """T-PERF3: /dashboard/table — константное число запросов, не зависит от числа единиц."""
    _add_measurements(db_session, 1, 120)
    small_response, small_count = _measure(db_session, client, "/dashboard/table")
    assert small_response.status_code == 200
    assert small_count <= 4

    _add_equipment(db_session, 3)
    big_response, big_count = _measure(db_session, client, "/dashboard/table")
    assert big_response.status_code == 200
    assert big_count == small_count
    assert big_count <= 4


def test_equipment_page_query_count_constant(client, db_session, seed_minimal):
    """T-PERF4: /equipment/{id} — константное число запросов независимо от истории."""
    _add_measurements(db_session, 1, 40)
    small_response, small_count = _measure(db_session, client, "/equipment/1?period=month")
    assert small_response.status_code == 200
    assert small_count <= 8

    _add_measurements(db_session, 1, 400)
    big_response, big_count = _measure(db_session, client, "/equipment/1?period=month")
    assert big_response.status_code == 200
    assert big_count == small_count


def test_equipment_api_query_count_constant(client, db_session, seed_minimal):
    """T-PERF5: /api/equipment и /api/dashboard/status — без N+1 по единицам."""
    small_list, small_list_count = _measure(db_session, client, "/api/equipment")
    small_status, small_status_count = _measure(db_session, client, "/api/dashboard/status")
    assert small_list.status_code == 200
    assert small_status.status_code == 200
    assert small_list_count <= 4
    assert small_status_count <= 4

    _add_equipment(db_session, 3)
    big_list, big_list_count = _measure(db_session, client, "/api/equipment")
    big_status, big_status_count = _measure(db_session, client, "/api/dashboard/status")
    assert big_list.status_code == 200
    assert big_status.status_code == 200
    assert big_list_count == small_list_count
    assert big_status_count == small_status_count
    assert len(big_list.json()) == 5
    assert len(big_status.json()) == 5


def test_dashboard_tasks_and_events_query_count(client, db_session, seed_minimal):
    """T-PERF6: /dashboard/tasks и /dashboard/events — без N+1 по задачам/измерениям."""
    for index, parameter in enumerate(
        ("pressure_discharge", "temperature_bearing", "vibration")
    ):
        db_session.add(
            MaintenanceTask(
                equipment_id=1 + (index % 2),
                parameter=parameter,
                type="Проверить",
                priority="planned",
                status="created",
            )
        )
    db_session.commit()
    _add_measurements(db_session, 1, 40)

    tasks_response, tasks_count = _measure(db_session, client, "/dashboard/tasks")
    events_response, events_count = _measure(db_session, client, "/dashboard/events")
    assert tasks_response.status_code == 200
    assert events_response.status_code == 200
    assert tasks_count <= 3
    assert events_count <= 7


def test_latest_measurements_one_query(db_session, seed_minimal):
    """T-PERF7: latest_measurements выполняет один SQL-запрос."""
    db_session.expunge_all()
    engine = db_session.get_bind()
    statements: list[str] = []

    def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        latest_measurements(db_session, 1)
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    assert len(statements) == 1
