"""Симулятор динамики: проигрывает сценарий измерений (SPEC 6, ADR-003).

Используется фоновым циклом в DEMO_MODE и CLI-скриптом simulate_dynamics.py.
Каждый шаг пишет измерения по всем единицам и параметрам сценария и прогоняет
мониторинг. Формат сценария: ``steps[].values[serial_no][parameter]``.
"""
import asyncio
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Equipment, Measurement
from app.models.common import utcnow
from app.services.monitoring import check_regulations
from app.services.resilience import run_with_lock_retry

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "synthetic"
SCENARIO_FILE = "measurements_scenario.json"

# motor_hours пишется раз в N шагов (значение по умолчанию; фактическое — в Settings)
MOTOR_HOURS_EVERY_N_STEPS = 5


@dataclass
class SimulatorState:
    """Состояние проигрывателя сценария (номер шага и последние моточасы)."""

    step_index: int = 0
    motor_hours: dict[str, float] = field(default_factory=dict)


def load_scenario() -> dict[str, Any]:
    """Прочитать сценарий измерений из data/synthetic/."""
    path = DATA_DIR / SCENARIO_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Не найден файл сценария: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def _last_motor_hours(db: Session, equipment_id: int) -> float | None:
    """Последнее значение motor_hours в БД (для монотонности)."""
    return db.scalar(
        select(func.max(Measurement.value)).where(
            Measurement.equipment_id == equipment_id,
            Measurement.parameter == "motor_hours",
        )
    )


def _step_targets(db: Session, step: dict[str, Any]) -> list[tuple[Equipment, dict[str, Any]]]:
    """Найти оборудование для всех серийных номеров шага."""
    targets: list[tuple[Equipment, dict[str, Any]]] = []
    values_by_serial = step.get("values") or {}
    for serial_no, values in values_by_serial.items():
        if not isinstance(values, dict):
            continue
        equipment = db.scalar(select(Equipment).where(Equipment.serial_no == serial_no))
        if equipment is None:
            logger.warning("Симулятор: неизвестный serial_no=%s — серия пропущена", serial_no)
            continue
        targets.append((equipment, values))
    return targets


def simulator_step(
    db: Session,
    state: SimulatorState,
    scenario: dict[str, Any] | None = None,
    motor_hours_every_n_steps: int | None = None,
) -> list[Measurement]:
    """Выполнить один шаг сценария: записать измерения и прогнать мониторинг.

    Коммитит сессию. Если в шаге нет известного оборудования или шагов нет —
    возвращает [] и не сдвигает состояние.
    """
    if scenario is None:
        scenario = load_scenario()

    steps = scenario.get("steps") or []
    if not steps:
        logger.warning("Симулятор: пустой сценарий — шаг пропущен")
        return []

    step = steps[state.step_index % len(steps)]
    targets = _step_targets(db, step)
    if not targets:
        logger.warning("Симулятор: в шаге нет известного оборудования — шаг пропущен")
        return []

    if motor_hours_every_n_steps is None:
        motor_hours_every_n_steps = get_settings().motor_hours_every_n_steps
    every = max(motor_hours_every_n_steps, 1)
    measured_at = utcnow()
    write_motor_hours = state.step_index % every == 0

    created: list[Measurement] = []
    for equipment, values in targets:
        serial_no = equipment.serial_no
        for parameter, raw_value in values.items():
            if parameter == "motor_hours" and not write_motor_hours:
                continue
            value = float(raw_value)
            if parameter == "motor_hours":
                last_value = state.motor_hours.get(serial_no)
                if last_value is None:
                    last_value = _last_motor_hours(db, equipment.id)
                if last_value is not None and value <= last_value:
                    value = last_value + 1.0
                state.motor_hours[serial_no] = value

            measurement = Measurement(
                equipment_id=equipment.id,
                parameter=parameter,
                value=value,
                measured_at=measured_at,
            )
            db.add(measurement)
            db.flush()
            check_regulations(db, measurement, equipment)
            created.append(measurement)

    db.commit()
    state.step_index += 1
    logger.info(
        "Симулятор: шаг %s phase=%s единиц=%s измерений=%s",
        state.step_index,
        step.get("phase", "?"),
        len(targets),
        len(created),
    )
    return created


def _run_step_once(state: SimulatorState, scenario: dict[str, Any]) -> list[Measurement]:
    """Один шаг в собственной сессии (для фонового цикла)."""

    def _step() -> list[Measurement]:
        with SessionLocal() as db:
            return simulator_step(db, state, scenario=scenario)

    return run_with_lock_retry(_step, description="simulator")


async def simulator_loop(
    interval_seconds: float | None = None,
    scenario: dict[str, Any] | None = None,
) -> None:
    """Фоновый цикл симулятора для DEMO_MODE: шаг раз в interval_seconds."""
    if interval_seconds is None:
        interval_seconds = get_settings().simulator_interval_seconds
    state = SimulatorState()
    if scenario is None:
        scenario = load_scenario()
    while True:
        try:
            await asyncio.to_thread(_run_step_once, state, scenario)
        except Exception:
            logger.exception("Ошибка шага симулятора")
        await asyncio.sleep(interval_seconds)
