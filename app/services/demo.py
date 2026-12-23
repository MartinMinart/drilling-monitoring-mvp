"""Демо-действия, общие для API и UI (SPEC 5-6).

Авария пишет crit-измерение и сразу прогоняет правила мониторинга,
чтобы задача появлялась и при вызове из UI, и из API.
"""
import logging

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    Equipment,
    MaintenanceHistory,
    MaintenanceTask,
    Measurement,
    Regulation,
    StatusEvent,
    TaskEvent,
)
from app.models.common import utcnow
from app.services.monitoring import check_regulations
from app.services.seed import (
    seed_history_if_empty,
    seed_if_empty,
    seed_measurements_if_empty,
)
from app.services.simulator import reset_simulator_state

logger = logging.getLogger(__name__)

# Демо-авария по давлению бурового насоса: чуть выше предела 28,0 МПа (docs/SOURCES.md)
MUD_PUMP_ACCIDENT_PRESSURE = 29.5


def ensure_demo_mode() -> None:
    """Вернуть 404, если демо-режим выключен (маршрута как бы нет)."""
    if not get_settings().demo_mode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo mode is disabled",
        )


def trigger_accident(db: Session) -> Measurement:
    """Записать crit-измерение по первому насосу и прогнать мониторинг.

    Параметр выбирается динамически: pressure_discharge, иначе pressure,
    иначе первый регламент типа оборудования.
    """
    equipment = db.scalar(select(Equipment).order_by(Equipment.id).limit(1))
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No equipment")

    regulations = list(
        db.scalars(
            select(Regulation)
            .where(Regulation.equipment_type == equipment.type)
            .order_by(Regulation.id)
        ).all()
    )
    regulation = next(
        (item for item in regulations if item.parameter == "pressure_discharge"),
        None,
    )
    if regulation is None:
        regulation = next(
            (item for item in regulations if item.parameter == "pressure"),
            None,
        )
    if regulation is None and regulations:
        regulation = regulations[0]

    if regulation is None:
        parameter = "pressure_discharge"
        value = 55.0
    else:
        parameter = regulation.parameter
        if equipment.type == "mud_pump" and parameter == "pressure_discharge":
            value = MUD_PUMP_ACCIDENT_PRESSURE
        elif regulation.crit_max is not None:
            value = regulation.crit_max + 5.0
        elif regulation.crit_min is not None:
            value = regulation.crit_min - 5.0
        else:
            value = 55.0

    measurement = Measurement(
        equipment_id=equipment.id,
        parameter=parameter,
        value=value,
        measured_at=utcnow(),
    )
    db.add(measurement)
    db.flush()
    check_regulations(db, measurement, equipment)
    db.commit()
    db.refresh(measurement)
    logger.info("Демо-авария: equipment=%s parameter=%s value=%s", equipment.id, parameter, value)
    return measurement


def reset_demo_data(db: Session) -> None:
    """Очистить измерения, задачи и историю ТО, затем пересеять синтетику."""
    db.execute(delete(Measurement))
    db.execute(delete(StatusEvent))
    db.execute(delete(TaskEvent))
    db.execute(delete(MaintenanceTask))
    db.execute(delete(MaintenanceHistory))
    db.commit()
    seed_if_empty(db)
    seed_history_if_empty(db)
    seed_measurements_if_empty(db)
    reset_simulator_state()
    logger.info("Демо-сброс: измерения, задачи и история ТО очищены и пересеяны")
