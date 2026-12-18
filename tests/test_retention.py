"""Тесты retention: удаление измерений старше RETENTION_HOURS."""
from datetime import timedelta

from sqlalchemy import func, select

from app.config import get_settings
from app.models import MaintenanceTask, Measurement
from app.models.common import utcnow
from app.services.retention import purge_old_measurements


def _add_measurement(db, equipment_id, parameter, age_hours):
    measurement = Measurement(
        equipment_id=equipment_id,
        parameter=parameter,
        value=30.0,
        measured_at=utcnow() - timedelta(hours=age_hours),
    )
    db.add(measurement)
    db.flush()
    return measurement


def test_purge_old_measurements_deletes_only_expired(seed_minimal):
    """T-RET1: удаляются только измерения старше RETENTION_HOURS."""
    _add_measurement(seed_minimal, 1, "pressure_discharge", 80)
    _add_measurement(seed_minimal, 1, "temperature_bearing", 10)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal, retention_hours=72)

    assert removed == 1
    remaining = seed_minimal.scalar(select(func.count()).select_from(Measurement))
    assert remaining == 1


def test_purge_uses_default_retention_from_settings(seed_minimal, monkeypatch):
    """T-RET2: в проде по умолчанию используется RETENTION_HOURS."""
    monkeypatch.setattr(get_settings(), "demo_mode", False)
    _add_measurement(seed_minimal, 1, "pressure_discharge", 73)
    _add_measurement(seed_minimal, 1, "pressure_discharge", 71)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal)

    assert removed == 1


def test_purge_deletes_in_batches(seed_minimal):
    """T-RET4: удаление идёт батчами и не теряет строки."""
    for index in range(7):
        _add_measurement(seed_minimal, 1, f"old_{index}", 100)
    _add_measurement(seed_minimal, 1, "fresh", 1)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal, retention_hours=72, batch_size=3)

    assert removed == 7
    remaining = seed_minimal.scalar(select(func.count()).select_from(Measurement))
    assert remaining == 1


def test_purge_keeps_tasks(seed_minimal):
    """T-RET3: retention не затрагивает задачи и историю."""
    seed_minimal.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure_discharge",
            type="Проверить насос",
            priority="planned",
            status="created",
        )
    )
    _add_measurement(seed_minimal, 1, "pressure_discharge", 100)
    seed_minimal.commit()

    purge_old_measurements(seed_minimal, retention_hours=72)

    count = seed_minimal.scalar(select(func.count()).select_from(MaintenanceTask))
    assert count == 1


def test_demo_retention_keeps_month_history(seed_minimal):
    """T-RET5: в DEMO_MODE retention 720 ч сохраняет 30-дневную историю."""
    _add_measurement(seed_minimal, 1, "pressure_discharge", 719)
    _add_measurement(seed_minimal, 1, "pressure_discharge", 721)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal)

    assert removed == 1
    remaining = seed_minimal.scalar(select(func.count()).select_from(Measurement))
    assert remaining == 1
