"""Автосед синтетики: если БД пустая, загружаем буровую, оборудование, паспорта,
историю ТО и регламенты."""
import json
import logging
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    DigitalPassport,
    Equipment,
    MaintenanceHistory,
    Measurement,
    Regulation,
    Rig,
)
from app.models.common import utcnow

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "synthetic"

# Шаг сценария измерений при холодном старте (SPEC 2, ADR-002)
MEASUREMENT_STEP_MINUTES = 10


def _load_json(name: str) -> Any:
    """Прочитать JSON-файл синтетики; при отсутствии — понятная ошибка."""
    path = DATA_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"Не найден файл синтетики: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def seed_if_empty(db: Session) -> None:
    """Засеять БД, если оборудования ещё нет. Идемпотентно."""
    existing = db.scalar(select(Equipment.id).limit(1))
    if existing is not None:
        return

    for item in _load_json("rig.json"):
        if db.get(Rig, item["id"]) is None:
            db.add(Rig(**item))
    db.flush()

    equipment_by_serial: dict[str, int] = {}
    for item in _load_json("equipment.json"):
        equipment = Equipment(
            model=item["model"],
            serial_no=item["serial_no"],
            install_date=date.fromisoformat(item["install_date"]),
            type=item["type"],
            rig_id=item["rig_id"],
            site=item["site"],
        )
        db.add(equipment)
        db.flush()
        equipment_by_serial[equipment.serial_no] = equipment.id
        db.add(
            DigitalPassport(
                equipment_id=equipment.id,
                inventory_no=item["inventory_no"],
                pdf_manual_url=item.get("pdf_manual_url"),
            )
        )

    for item in _load_json("maintenance_history.json"):
        equipment_id = equipment_by_serial.get(item["serial_no"])
        if equipment_id is None:
            raise ValueError(
                f"История ТО ссылается на неизвестный serial_no: {item['serial_no']}"
            )
        db.add(
            MaintenanceHistory(
                equipment_id=equipment_id,
                date=date.fromisoformat(item["date"]),
                type=item["type"],
                comment=item.get("comment"),
            )
        )

    for item in _load_json("regulations.json"):
        db.add(Regulation(**item))

    db.commit()


def seed_history_if_empty(db: Session) -> None:
    """Восстановить историю ТО из синтетики, если её нет (после сброса демо).

    Записи с неизвестным serial_no пропускаются: в демо набор оборудования может
    быть уже минимальным.
    """
    if db.scalar(select(MaintenanceHistory.id).limit(1)) is not None:
        return

    serial_to_id = {item.serial_no: item.id for item in db.scalars(select(Equipment))}
    for item in _load_json("maintenance_history.json"):
        equipment_id = serial_to_id.get(item["serial_no"])
        if equipment_id is None:
            logger.warning(
                "История ТО: неизвестный serial_no=%s — запись пропущена",
                item["serial_no"],
            )
            continue
        db.add(
            MaintenanceHistory(
                equipment_id=equipment_id,
                date=date.fromisoformat(item["date"]),
                type=item["type"],
                comment=item.get("comment"),
            )
        )
    db.commit()


def seed_measurements_if_empty(db: Session) -> None:
    """Проиграть сценарий измерений, если в БД нет ни одного измерения.

    Сценарий раскладывается назад от now(UTC) с шагом 10 минут, поэтому после
    холодного старта Render дашборд показывает «живые» данные, а не сплошной
    unknown. Идемпотентно: при наличии любых измерений ничего не делает.
    """
    if db.scalar(select(Measurement.id).limit(1)) is not None:
        return

    scenario = _load_json("measurements_scenario.json")
    serial_no = scenario.get("equipment_serial")
    equipment = db.scalar(select(Equipment).where(Equipment.serial_no == serial_no))
    if equipment is None:
        logger.warning(
            "Сев измерений: неизвестный serial_no=%s — сценарий пропущен",
            serial_no,
        )
        return

    steps = scenario.get("steps") or []
    if not steps:
        logger.warning("Сев измерений: сценарий пуст — пропуск")
        return

    now = utcnow()
    last_index = len(steps) - 1
    parameters: set[str] = set()
    for index, step in enumerate(steps):
        measured_at = now - timedelta(minutes=MEASUREMENT_STEP_MINUTES * (last_index - index))
        for parameter, value in step["values"].items():
            parameters.add(parameter)
            db.add(
                Measurement(
                    equipment_id=equipment.id,
                    parameter=parameter,
                    value=float(value),
                    measured_at=measured_at,
                )
            )
    db.commit()
    logger.info(
        "Сев измерений: %s шагов × %s параметров для %s",
        len(steps),
        len(parameters),
        equipment.serial_no,
    )
