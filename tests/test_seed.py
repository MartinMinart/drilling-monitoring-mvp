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

SCENARIO_VALUES = 43  # 13×2 буровых + 6×2 питающих + 5 вспомогательный
HISTORY_POINTS = 720 * SCENARIO_VALUES


def test_seed_loads_synthetic_data(db_session):
    """Автосед загружает буровую, 5 насосов, паспорта, историю ТО и 24 регламента."""
    seed_if_empty(db_session)

    assert db_session.scalar(select(func.count()).select_from(Rig)) == 1
    assert db_session.scalar(select(func.count()).select_from(Equipment)) == 5
    assert db_session.scalar(select(func.count()).select_from(DigitalPassport)) == 5
    assert db_session.scalar(select(func.count()).select_from(Regulation)) == 24
    assert db_session.scalar(select(func.count()).select_from(MaintenanceHistory)) == 6

    equipment = db_session.scalar(select(Equipment).where(Equipment.serial_no == "SN-001"))
    assert equipment is not None
    assert equipment.model == "УНБТ-950L"
    assert equipment.type == "mud_pump"
    assert equipment.role == "main"
    assert equipment.site == "БУ Северная-7"
    assert equipment.rig.name == "БУ Северная-7"

    types = {
        item.type
        for item in db_session.scalars(select(Equipment)).all()
    }
    assert types == {"mud_pump", "charge_pump", "aux_pump"}
    regulation_types = {
        item.equipment_type
        for item in db_session.scalars(select(Regulation)).all()
    }
    assert regulation_types <= types
    counts = {
        t: db_session.scalar(
            select(func.count()).select_from(Regulation).where(Regulation.equipment_type == t)
        )
        for t in ("mud_pump", "charge_pump", "aux_pump")
    }
    assert counts == {"mud_pump": 13, "charge_pump": 6, "aux_pump": 5}

    motor_hours = db_session.scalar(
        select(Regulation).where(
            Regulation.equipment_type == "mud_pump",
            Regulation.parameter == "motor_hours",
        )
    )
    assert motor_hours.warn_min is None
    assert motor_hours.crit_min is None
    assert motor_hours.crit_max == 6000.0
    assert motor_hours.interval_hours == 500


def test_seed_maintenance_history_dates_are_relative(db_session):
    """История ТО: дата = UTC-сегодня минус days_ago из синтетики."""
    seed_if_empty(db_session)
    today = utcnow().date()
    serial_by_id = {
        equipment.id: equipment.serial_no
        for equipment in db_session.scalars(select(Equipment)).all()
    }
    actual = {
        (serial_by_id[item.equipment_id], item.type): item.date
        for item in db_session.scalars(select(MaintenanceHistory)).all()
    }
    expected = {
        ("SN-001", "Замена масла"): 51,
        ("SN-001", "Осмотр подшипников"): 21,
        ("SN-002", "Осмотр подшипников"): 37,
        ("SN-003", "Замена уплотнений"): 68,
        ("SN-004", "Замена смазки"): 17,
        ("SN-005", "Проверка сальников"): 12,
    }
    assert set(actual) == set(expected)
    for key, days_ago in expected.items():
        assert actual[key] == today - timedelta(days=days_ago)


def test_seed_is_idempotent(db_session):
    """Повторный сев не дублирует данные."""
    seed_if_empty(db_session)
    seed_if_empty(db_session)

    assert db_session.scalar(select(func.count()).select_from(Equipment)) == 5
    assert db_session.scalar(select(func.count()).select_from(Rig)) == 1
    assert db_session.scalar(select(func.count()).select_from(Regulation)) == 24


def test_seed_reports_missing_files(db_session, monkeypatch, tmp_path):
    """Если файлов синтетики нет — понятная ошибка, а не трейсбек о Kein File."""
    monkeypatch.setattr("app.services.seed.DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match="Не найден файл синтетики") as excinfo:
        seed_if_empty(db_session)

    assert ".json" in str(excinfo.value)


def test_seed_rejects_unknown_regulation_type(db_session, monkeypatch):
    """Регламент с equipment_type вне состава оборудования — ValueError."""
    from app.services import seed as seed_module

    original_load_json = seed_module._load_json

    def fake_load_json(name):
        data = original_load_json(name)
        if name == "regulations.json":
            return [dict(data[0], equipment_type="unknown_type")]
        return data

    monkeypatch.setattr(seed_module, "_load_json", fake_load_json)

    with pytest.raises(ValueError, match="equipment_type"):
        seed_if_empty(db_session)


def test_seed_measurements_fills_last_hour(db_session):
    """T-SEED1: сценарий раскладывается по 5 единицам и 13 параметрам."""
    seed_if_empty(db_session)
    seed_measurements_if_empty(db_session)

    measurements = db_session.scalars(select(Measurement)).all()
    assert len(measurements) == 6 * SCENARIO_VALUES
    assert {item.parameter for item in measurements} == {
        "pressure_discharge",
        "pressure_inlet",
        "temperature_mud",
        "temperature_bearing",
        "temperature_reducer",
        "vibration",
        "stroke_rate",
        "compensator_pressure",
        "lube_pressure",
        "level_doliv",
        "current_motor",
        "power_kw",
        "motor_hours",
    }
    assert {item.equipment_id for item in measurements} == {1, 2, 3, 4, 5}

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
    """T-SEED3: после сева измерений все пять насосов — «Норма», а не unknown."""
    seed_if_empty(db_session)
    seed_measurements_if_empty(db_session)

    for equipment in db_session.scalars(select(Equipment)).all():
        assert equipment_status(db_session, equipment) == ("ok", [])


def test_seed_history_loads_month(db_session):
    """T-SEED4: история — 720 точек × 43 ряда (5 единиц), монотонные моточасы."""
    seed_if_empty(db_session)

    added = seed_measurements_history_if_empty(db_session)

    assert added == HISTORY_POINTS
    assert db_session.scalar(select(func.count()).select_from(Measurement)) == HISTORY_POINTS

    measurements = db_session.scalars(select(Measurement)).all()
    assert len({item.parameter for item in measurements}) == 13
    assert {item.equipment_id for item in measurements} == {1, 2, 3, 4, 5}

    pressure_times = db_session.scalars(
        select(Measurement.measured_at).where(
            Measurement.equipment_id == 1,
            Measurement.parameter == "pressure_discharge",
        )
    ).all()
    now = utcnow()
    newest = max(as_utc(item) for item in pressure_times)
    oldest = min(as_utc(item) for item in pressure_times)
    assert timedelta(0) <= now - newest < timedelta(hours=1)
    assert timedelta(hours=718) <= now - oldest <= timedelta(hours=720)

    for equipment_id, start in ((1, 1200.0), (3, 600.0)):
        motor_hours = list(
            db_session.scalars(
                select(Measurement.value)
                .where(
                    Measurement.equipment_id == equipment_id,
                    Measurement.parameter == "motor_hours",
                )
                .order_by(Measurement.measured_at.asc(), Measurement.id.asc())
            )
        )
        assert len(motor_hours) == 720
        assert motor_hours == sorted(motor_hours)
        assert len(set(motor_hours)) == 720
        assert motor_hours[0] == pytest.approx(start)
        assert motor_hours[-1] == pytest.approx(start + 719.0)


def test_seed_history_is_idempotent(db_session):
    """T-SEED5: повторный сев истории не дублирует строки."""
    seed_if_empty(db_session)
    assert seed_measurements_history_if_empty(db_session) == HISTORY_POINTS

    assert seed_measurements_history_if_empty(db_session) == 0
    assert (
        db_session.scalar(select(func.count()).select_from(Measurement)) == HISTORY_POINTS
    )

def test_seed_history_makes_dashboard_ok(db_session):
    """T-SEED6: после сева 30-дневной истории последние точки в норме."""
    seed_if_empty(db_session)

    added = seed_measurements_history_if_empty(db_session)

    assert added == HISTORY_POINTS
    for equipment in db_session.scalars(select(Equipment)).all():
        assert equipment_status(db_session, equipment) == ("ok", [])


def test_seed_init_order_leaves_latest_ok(db_session):
    """T-SEED7: порядок сева как в init_db/lifespan оставляет последние точки в норме."""
    seed_if_empty(db_session)
    seed_measurements_history_if_empty(db_session)
    seed_measurements_if_empty(db_session)

    for equipment in db_session.scalars(select(Equipment)).all():
        assert equipment_status(db_session, equipment) == ("ok", [])
