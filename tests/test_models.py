"""Тесты моделей: T-M1..T-M5 (SPEC 0.3)."""
from datetime import date, datetime, timezone

from sqlalchemy import inspect, select

from app.models import (
    DigitalPassport,
    Equipment,
    MaintenanceHistory,
    Measurement,
    Regulation,
    Rig,
)
from app.models.task import (
    ALL_STATUSES,
    PRIORITY_PLANNED,
    PRIORITY_URGENT,
    STATUS_CLOSED,
    STATUS_CREATED,
    MaintenanceTask,
)


def test_equipment_rig_and_passport(db_session):
    """T-M1: Equipment + Rig FK + site + DigitalPassport (1:1)."""
    rig = Rig(id=1, name="БУ Северная-7")
    db_session.add(rig)
    db_session.flush()

    equipment = Equipment(
        model="УНБТ-950L",
        serial_no="SN-100",
        install_date=date(2024, 5, 1),
        type="mud_pump",
        role="main",
        rig_id=rig.id,
        site="БУ Северная-7",
    )
    db_session.add(equipment)
    db_session.flush()

    db_session.add(
        DigitalPassport(
            equipment_id=equipment.id,
            inventory_no="INV-100",
            pdf_manual_url="/static/manuals/x.pdf",
        )
    )
    db_session.commit()

    loaded = db_session.scalar(select(Equipment).where(Equipment.id == equipment.id))
    assert loaded is not None
    assert loaded.site == "БУ Северная-7"
    assert loaded.type == "mud_pump"
    assert loaded.role == "main"
    assert loaded.rig is not None
    assert loaded.rig.name == "БУ Северная-7"
    assert loaded.passport is not None
    assert loaded.passport.inventory_no == "INV-100"


def test_equipment_measurements_one_to_many_and_index(db_session):
    """T-M2: Equipment -> Measurement (1:много) + индекс (equipment_id, measured_at)."""
    db_session.add(Rig(id=1, name="БУ Северная-7"))
    db_session.flush()

    equipment = Equipment(
        model="Derrick Premium 250 (ГШН DE 250)",
        serial_no="SN-101",
        install_date=date(2024, 6, 15),
        type="charge_pump",
        role="charge",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(equipment)
    db_session.flush()

    now = datetime.now(timezone.utc)
    db_session.add_all(
        [
            Measurement(
                equipment_id=equipment.id,
                parameter="pressure_discharge",
                value=30.0,
                measured_at=now,
            ),
            Measurement(
                equipment_id=equipment.id,
                parameter="pressure_discharge",
                value=35.0,
                measured_at=now,
            ),
        ]
    )
    db_session.commit()

    loaded = db_session.scalar(select(Equipment).where(Equipment.id == equipment.id))
    assert len(loaded.measurements) == 2

    inspector = inspect(db_session.bind)
    index_names = {ix["name"] for ix in inspector.get_indexes("measurement")}
    assert "ix_measurement_eq_time" in index_names


def test_regulation_nullable_min_thresholds(db_session):
    """T-M3: Regulation — 4 порога, min nullable (motor_hours), unit."""
    with_min = Regulation(
        equipment_type="mud_pump",
        parameter="vibration",
        unit="мм/с",
        warn_min=0.0,
        warn_max=7.0,
        crit_min=0.0,
        crit_max=11.0,
        action="Проверить подшипники",
        interval_hours=0,
    )
    counter = Regulation(
        equipment_type="mud_pump",
        parameter="motor_hours",
        unit="ч",
        warn_min=None,
        warn_max=5000.0,
        crit_min=None,
        crit_max=6000.0,
        action="Плановое ТО",
        interval_hours=500,
    )
    db_session.add_all([with_min, counter])
    db_session.commit()

    loaded = db_session.scalar(select(Regulation).where(Regulation.id == with_min.id))
    assert loaded.unit == "мм/с"
    assert loaded.warn_min == 0.0
    assert loaded.crit_max == 11.0

    loaded_counter = db_session.scalar(select(Regulation).where(Regulation.id == counter.id))
    assert loaded_counter.warn_min is None
    assert loaded_counter.crit_min is None
    assert loaded_counter.warn_max == 5000.0
    assert loaded_counter.crit_max == 6000.0
    assert loaded_counter.interval_hours == 500


def test_task_statuses_priority_comment_closed_reason(db_session):
    """T-M4: MaintenanceTask — коды статусов, priority, comment, closed_reason, closed_at."""
    db_session.add(Rig(id=1, name="БУ Северная-7"))
    db_session.flush()

    assert STATUS_CREATED == "created"
    assert STATUS_CLOSED == "closed"
    assert set(ALL_STATUSES) == {
        "created",
        "assigned",
        "in_progress",
        "done",
        "closed",
        "cancelled",
    }

    equipment = Equipment(
        model="УНБТ-950L",
        serial_no="SN-102",
        install_date=date(2024, 5, 1),
        type="mud_pump",
        role="main",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(equipment)
    db_session.flush()

    task = MaintenanceTask(
        equipment_id=equipment.id,
        parameter="pressure_discharge",
        type="Проверить насос",
        status=STATUS_CREATED,
        priority=PRIORITY_URGENT,
        comment="Рост давления",
    )
    db_session.add(task)
    db_session.commit()

    assert task.status == STATUS_CREATED
    assert task.priority == PRIORITY_URGENT
    assert task.closed_at is None
    assert task.closed_reason is None

    task.priority = PRIORITY_PLANNED
    task.status = STATUS_CLOSED
    task.closed_reason = "auto_ok"
    task.closed_at = datetime.now(timezone.utc)
    db_session.commit()

    loaded = db_session.scalar(select(MaintenanceTask).where(MaintenanceTask.id == task.id))
    assert loaded.status == STATUS_CLOSED
    assert loaded.priority == PRIORITY_PLANNED
    assert loaded.comment == "Рост давления"
    assert loaded.closed_reason == "auto_ok"
    assert loaded.closed_at is not None


def test_maintenance_history_relation(db_session):
    """T-M5: MaintenanceHistory связана с Equipment (1:много)."""
    db_session.add(Rig(id=1, name="БУ Северная-7"))
    db_session.flush()

    equipment = Equipment(
        model="ШН-150",
        serial_no="SN-103",
        install_date=date(2025, 1, 20),
        type="aux_pump",
        role="aux",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(equipment)
    db_session.flush()

    db_session.add_all(
        [
            MaintenanceHistory(
                equipment_id=equipment.id,
                date=date(2025, 11, 1),
                type="Замена масла",
                comment="ТО-1",
            ),
            MaintenanceHistory(
                equipment_id=equipment.id,
                date=date(2025, 12, 1),
                type="Осмотр подшипников",
                comment=None,
            ),
        ]
    )
    db_session.commit()

    loaded = db_session.scalar(select(Equipment).where(Equipment.id == equipment.id))
    assert len(loaded.history) == 2
    assert loaded.history[0].type == "Замена масла"
    assert loaded.history[1].comment is None
