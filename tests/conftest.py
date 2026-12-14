"""Общие фикстуры тестов: in-memory SQLite + StaticPool, тестовая сессия, клиент."""
from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (регистрирует модели в metadata)
from app.database import Base, get_db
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
    """Минимальный набор: буровая, 2 насоса с паспортами, 4 регламента."""
    db_session.add(Rig(id=1, name=SITE))
    db_session.flush()

    for index, model in enumerate(("УНБТ-950", "НБТ-600"), start=1):
        equipment = Equipment(
            model=model,
            serial_no=f"SN-{index:03d}",
            install_date=date(2024, 5, 1),
            type="pump",
            rig_id=1,
            site=SITE,
        )
        db_session.add(equipment)
        db_session.flush()
        db_session.add(
            DigitalPassport(
                equipment_id=equipment.id,
                inventory_no=f"INV-{index:03d}",
                pdf_manual_url=f"/static/manuals/pump_{index}.pdf",
            )
        )

    db_session.add_all(
        [
            Regulation(
                equipment_type="pump",
                parameter="pressure",
                unit="бар",
                warn_min=10.0,
                warn_max=45.0,
                crit_min=8.0,
                crit_max=50.0,
                action="Проверить насос и давление в нагнетательной линии",
                interval_hours=0,
            ),
            Regulation(
                equipment_type="pump",
                parameter="temperature",
                unit="°C",
                warn_min=20.0,
                warn_max=70.0,
                crit_min=10.0,
                crit_max=80.0,
                action="Проверить систему охлаждения и подшипники",
                interval_hours=0,
            ),
            Regulation(
                equipment_type="pump",
                parameter="vibration",
                unit="мм/с",
                warn_min=0.0,
                warn_max=7.0,
                crit_min=0.0,
                crit_max=11.0,
                action="Проверить центровку и состояние подшипников",
                interval_hours=0,
            ),
            Regulation(
                equipment_type="pump",
                parameter="motor_hours",
                unit="ч",
                warn_min=None,
                warn_max=5000.0,
                crit_min=None,
                crit_max=6000.0,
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
