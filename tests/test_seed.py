"""Тесты автоседа: синтетика загружается, идемпотентно, с понятной ошибкой."""
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.models import (
    DigitalPassport,
    Equipment,
    MaintenanceHistory,
    Measurement,
    Regulation,
    Rig,
)
from app.models.common import as_utc, utcnow
from app.services.monitoring import equipment_status
from app.services.seed import (
    seed_if_empty,
    seed_measurements_history_if_empty,
    seed_measurements_if_empty,
)


def test_seed_loads_synthetic_data(db_session):
    """Автосед загружает буровую, насосы, паспорта, историю ТО и регламенты."""
    seed_if_empty(db_session)

    assert db_session.scalar(select(func.count()).select_from(Rig)) == 1
    assert db_session.scalar(select(func.count()).select_from(Equipment)) == 4
    assert db_session.scalar(select(func.count()).select_from(DigitalPassport)) == 4
    assert db_session.scalar(select(func.count()).select_from(Regulation)) == 4
    assert db_session.scalar(select(func.count()).select_from(MaintenanceHistory)) >= 2

    equipment = db_session.scalar(select(Equipment).where(Equipment.serial_no == "SN-001"))
    assert equipment is not None
    assert equipment.site == "БУ Северная-7"
    assert equipment.rig.name == "БУ Северная-7"

    motor_hours = db_session.scalar(
        select(Regulation).where(Regulation.parameter == "motor_hours")
    )
    assert motor_hours.warn_min is None
    assert motor_hours.crit_min is None
    assert motor_hours.crit_max == 6000.0


def test_seed_is_idempotent(db_session):
    """Повторный сев не дублирует данные."""
    seed_if_empty(db_session)
    seed_if_empty(db_session)

    assert db_session.scalar(select(func.count()).select_from(Equipment)) == 4
    assert db_session.scalar(select(func.count()).select_from(Rig)) == 1
    assert db_session.scalar(select(func.count()).select_from(Regulation)) == 4


def test_seed_reports_missing_files(db_session, monkeypatch, tmp_path):
    """Если файлов синтетики нет — понятная ошибка, а не трейсбек о Kein File."""
    monkeypatch.setattr("app.services.seed.DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="Не найден файл синтетики") as excinfo:
        seed_if_empty(db_session)

    assert ".json" in str(excinfo.value)


def test_seed_measurements_fills_last_hour(db_session):
    """T-SEED1: сценарий раскладывается по 4 параметрам за последний час."""
    seed_if_empty(db_session)
    seed_measurements_if_empty(db_session)

    measurements = db_session.scalars(select(Measurement)).all()
    assert len(measurements) == 24  # 6 шагов × 4 параметра
    assert {item.parameter for item in measurements} == {
        "pressure",
        "temperature",
        "vibration",
        "motor_hours",
    }
    assert {item.equipment_id for item in measurements} == {1}  # SN-001

    now = utcnow()
    newest = max(as_utc(item.measured_at) for item in measurements)
    oldest = min(as_utc(item.measured_at) for item in measurements)
    assert timedelta(0) <= now - newest < timedelta(minutes=1)
    assert timedelta(minutes=40) <= now - oldest <= timedelta(minutes=70)


def test_seed_measurements_is_idempotent(db_session):
    """T-SEED2: при наличии измерений повторный вызов ничего не делает."""
    seed_if_empty(db_session)
    seed_measurements_if_empty(db_session)
    before = db_session.scalar(select(func.count()).select_from(Measurement))

    seed_measurements_if_empty(db_session)

    assert db_session.scalar(select(func.count()).select_from(Measurement)) == before


def test_seed_measurements_makes_dashboard_ok(db_session):
    """T-SEED3: после сева измерений первый насос — «Норма», а не unknown."""
    seed_if_empty(db_session)
    seed_measurements_if_empty(db_session)

    equipment = db_session.scalar(select(Equipment).where(Equipment.serial_no == "SN-001"))
    assert equipment_status(db_session, equipment) == ("ok", [])


def test_seed_history_loads_month(db_session):
    """T-SEED4: история — 30 дней × 24 часа × 4 параметра, монотонные моточасы."""
    seed_if_empty(db_session)

    added = seed_measurements_history_if_empty(db_session)

    assert added == 720 * 4
    assert db_session.scalar(select(func.count()).select_from(Measurement)) == 2880

    measurements = db_session.scalars(select(Measurement)).all()
    assert {item.parameter for item in measurements} == {
        "pressure",
        "temperature",
        "vibration",
        "motor_hours",
    }
    assert {item.equipment_id for item in measurements} == {1}  # SN-001

    pressure_times = db_session.scalars(
        select(Measurement.measured_at).where(Measurement.parameter == "pressure")
    ).all()
    now = utcnow()
    newest = max(as_utc(item) for item in pressure_times)
    oldest = min(as_utc(item) for item in pressure_times)
    assert timedelta(0) <= now - newest < timedelta(hours=1)
    assert timedelta(hours=718) <= now - oldest <= timedelta(hours=720)

    motor_hours = list(
        db_session.scalars(
            select(Measurement.value)
            .where(Measurement.parameter == "motor_hours")
            .order_by(Measurement.measured_at.asc(), Measurement.id.asc())
        )
    )
    assert len(motor_hours) == 720
    assert motor_hours == sorted(motor_hours)
    assert motor_hours[0] == pytest.approx(1200.0)
    assert motor_hours[-1] == pytest.approx(1919.0)


def test_seed_history_is_idempotent(db_session):
    """T-SEED5: повторный сев истории не дублирует строки."""
    seed_if_empty(db_session)
    assert seed_measurements_history_if_empty(db_session) == 2880

    assert seed_measurements_history_if_empty(db_session) == 0
    assert db_session.scalar(select(func.count()).select_from(Measurement)) == 2880
