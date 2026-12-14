"""Тесты автоседа: синтетика загружается, идемпотентно, с понятной ошибкой."""
import pytest
from sqlalchemy import func, select

from app.models import DigitalPassport, Equipment, MaintenanceHistory, Regulation, Rig
from app.services.seed import seed_if_empty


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
