"""Общие фикстуры тестов: in-memory SQLite + StaticPool, тестовая сессия, клиент."""
from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (регистрирует модели в metadata)
from app.database import Base, apply_sqlite_pragmas, get_db
from app.main import app
from app.models import DigitalPassport, Equipment, Regulation, Rig

SITE = "БУ Северная-7"


@pytest.fixture()
def db_engine() -> Generator[Engine, None, None]:
    """Изолированная in-memory SQLite: одна на тест, StaticPool = одна коннекция."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    apply_sqlite_pragmas(engine)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    """Сессия поверх тестового движка."""
    session = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def seed_minimal(db_session: Session) -> Session:
    """Минимальный набор: буровая, 2 насоса с паспортами, 8 регламентов (4 на тип)."""
    db_session.add(Rig(id=1, name=SITE))
    db_session.flush()

    units = (
        ("УНБТ-950L", "mud_pump", "main", "pump_unbt950.pdf"),
        ("Derrick Premium 250 (ГШН DE 250)", "charge_pump", "charge", "pump_de250.pdf"),
    )
    for index, (model, equipment_type, role, pdf_name) in enumerate(units, start=1):
        equipment = Equipment(
            model=model,
            serial_no=f"SN-{index:03d}",
            install_date=date(2024, 5, 1),
            type=equipment_type,
            role=role,
            rig_id=1,
            site=SITE,
        )
        db_session.add(equipment)
        db_session.flush()
        db_session.add(
            DigitalPassport(
                equipment_id=equipment.id,
                inventory_no=f"INV-{index:03d}",
                pdf_manual_url=f"/static/manuals/{pdf_name}",
            )
        )

    thresholds = (
        (
            "mud_pump",
            (20.0, 28.0, 16.0, 32.0),
            (None, 70.0, None, 80.0),
            (None, 7.0, None, 11.0),
            (None, 5000.0, None, 6000.0),
        ),
        (
            "charge_pump",
            (0.3, 0.9, 0.2, 1.2),
            (None, 65.0, None, 75.0),
            (None, 4.5, None, 7.1),
            (None, 4000.0, None, 5000.0),
        ),
    )
    for (
        equipment_type,
        pressure_thresholds,
        temperature_thresholds,
        vibration_thresholds,
        motor_thresholds,
    ) in thresholds:
        p_warn_min, p_warn_max, p_crit_min, p_crit_max = pressure_thresholds
        t_warn_min, t_warn_max, t_crit_min, t_crit_max = temperature_thresholds
        v_warn_min, v_warn_max, v_crit_min, v_crit_max = vibration_thresholds
        m_warn_min, m_warn_max, m_crit_min, m_crit_max = motor_thresholds
        db_session.add_all(
            [
                Regulation(
                    equipment_type=equipment_type,
                    parameter="pressure_discharge",
                    unit="МПа",
                    warn_min=p_warn_min,
                    warn_max=p_warn_max,
                    crit_min=p_crit_min,
                    crit_max=p_crit_max,
                    action="Проверить давление нагнетания",
                    interval_hours=0,
                ),
                Regulation(
                    equipment_type=equipment_type,
                    parameter="temperature_bearing",
                    unit="°C",
                    warn_min=t_warn_min,
                    warn_max=t_warn_max,
                    crit_min=t_crit_min,
                    crit_max=t_crit_max,
                    action="Проверить температуру подшипников",
                    interval_hours=0,
                ),
                Regulation(
                    equipment_type=equipment_type,
                    parameter="vibration",
                    unit="мм/с",
                    warn_min=v_warn_min,
                    warn_max=v_warn_max,
                    crit_min=v_crit_min,
                    crit_max=v_crit_max,
                    action="Проверить вибрацию и центровку",
                    interval_hours=0,
                ),
                Regulation(
                    equipment_type=equipment_type,
                    parameter="motor_hours",
                    unit="ч",
                    warn_min=m_warn_min,
                    warn_max=m_warn_max,
                    crit_min=m_crit_min,
                    crit_max=m_crit_max,
                    action="Плановое ТО: замена масла каждые 500 моточасов",
                    interval_hours=500,
                ),
            ]
        )
    db_session.commit()
    return db_session


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """TestClient с подменой get_db на тестовую сессию.

    Без context manager: lifespan не запускается, реальная data/demo.db не трогается.
    """

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
