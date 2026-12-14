"""Тесты retention: удаление измерений старше RETENTION_HOURS."""
from datetime import timedelta

from sqlalchemy import func, select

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
    _add_measurement(seed_minimal, 1, "pressure", 80)
    _add_measurement(seed_minimal, 1, "temperature", 10)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal, retention_hours=72)

    assert removed == 1
    remaining = seed_minimal.scalar(select(func.count()).select_from(Measurement))
    assert remaining == 1


def test_purge_uses_default_retention_from_settings(seed_minimal):
    """T-RET2: по умолчанию используется RETENTION_HOURS из настроек."""
    _add_measurement(seed_minimal, 1, "pressure", 73)
    _add_measurement(seed_minimal, 1, "pressure", 71)
    seed_minimal.commit()

    removed = purge_old_measurements(seed_minimal)

    assert removed == 1


def test_purge_keeps_tasks(seed_minimal):
    """T-RET3: retention не затрагивает задачи и историю."""
    seed_minimal.add(
        MaintenanceTask(
            equipment_id=1,
            parameter="pressure",
            type="Проверить насос",
            priority="planned",
            status="created",
        )
    )
    _add_measurement(seed_minimal, 1, "pressure", 100)
    seed_minimal.commit()

    purge_old_measurements(seed_minimal, retention_hours=72)

    count = seed_minimal.scalar(select(func.count()).select_from(MaintenanceTask))
    assert count == 1
