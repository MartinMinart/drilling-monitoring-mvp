"""Симулятор динамики: проигрывает сценарий измерений (SPEC 6, ADR-003).

Используется фоновым циклом в DEMO_MODE и CLI-скриптом simulate_dynamics.py.
Каждый шаг пишет измерения по всем единицам и параметрам сценария и прогоняет
мониторинг. Статусы случайные: на шаге 0–2 критичных параметра (детерминированный
seed из Settings), первый шаг — все параметры в норме; раз в N шагов одна единица
пропускается (имитация обрыва связи) и становится unknown по устареванию.
Формат сценария: ``steps[].values[serial_no][parameter]``.
"""
import asyncio
import json
import logging
import random
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Equipment, Measurement, Regulation
from app.models.common import utcnow
from app.services.monitoring import check_regulations, classify_status
from app.services.resilience import run_with_lock_retry

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "synthetic"
SCENARIO_FILE = "measurements_scenario.json"

# motor_hours пишется раз в N шагов (значение по умолчанию; фактическое — в Settings)
MOTOR_HOURS_EVERY_N_STEPS = 5
# Случайные статусы: не больше 2 crit-параметров на шаг (не все насосы красные)
DEFAULT_SIMULATOR_SEED = 42
MAX_CRIT_PARAMETERS_PER_STEP = 2
# Имитация обрыва связи: в конце каждого цикла из N шагов одна единица молчит D шагов.
# При интервале 120 с и demo_stale_seconds=300 три пропуска = 360 с > 300 с → unknown.
OUTAGE_EVERY_N_STEPS = 10
OUTAGE_DURATION_STEPS = 3
# motor_hours — медленный счётчик, его не выбираем случайным crit
_NON_CRIT_PARAMETERS = frozenset({"motor_hours"})

_state_lock = threading.Lock()


@dataclass
class SimulatorState:
    """Состояние проигрывателя сценария (номер шага и последние моточасы)."""

    step_index: int = 0
    motor_hours: dict[str, float] = field(default_factory=dict)


_default_state = SimulatorState()


def reset_simulator_state() -> None:
    """Сбросить общее состояние симулятора (следующий шаг снова первый, all ok)."""
    with _state_lock:
        _default_state.step_index = 0
        _default_state.motor_hours.clear()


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


def _crit_value(regulation: Regulation) -> float:
    """Значение за критическим порогом (случайный crit на шаге)."""
    if regulation.crit_max is not None:
        margin = max(abs(regulation.crit_max) * 0.05, 0.1)
        return round(regulation.crit_max + margin, 2)
    if regulation.crit_min is not None:
        margin = max(abs(regulation.crit_min) * 0.05, 0.1)
        return round(regulation.crit_min - margin, 2)
    return 0.0


def _ok_value(regulation: Regulation, fallback: float) -> float:
    """Значение в норме внутри warn-границ (для не-crit параметров шага)."""
    low = regulation.warn_min
    high = regulation.warn_max
    if low is not None and high is not None:
        candidate = (low + high) / 2
    elif high is not None:
        candidate = high * 0.75
    elif low is not None:
        candidate = low * 1.1
    else:
        return fallback
    return round(candidate, 2)


def _outage_serial(
    step_index: int,
    targets: list[tuple[Equipment, dict[str, Any]]],
    seed: int,
    every: int,
    duration: int,
) -> str | None:
    """Серийный номер единицы в имитации обрыва связи на этом шаге (или None)."""
    if every <= 0 or duration <= 0 or not targets:
        return None
    cycle_length = max(every, duration)
    offset = step_index % cycle_length
    if offset < cycle_length - duration:
        return None
    cycle = step_index // cycle_length
    rng = random.Random(seed * 1_000_003 + cycle * 7_919 + 101)
    return targets[rng.randrange(len(targets))][0].serial_no


def _regulations_by_type(
    db: Session, targets: list[tuple[Equipment, dict[str, Any]]]
) -> dict[str, dict[str, Regulation]]:
    """Регламенты типов оборудования шага: type -> parameter -> Regulation."""
    result: dict[str, dict[str, Regulation]] = {}
    for equipment, _ in targets:
        if equipment.type in result:
            continue
        regulations = db.scalars(
            select(Regulation).where(Regulation.equipment_type == equipment.type)
        ).all()
        result[equipment.type] = {
            regulation.parameter: regulation for regulation in regulations
        }
    return result


def simulator_step(
    db: Session,
    state: SimulatorState,
    scenario: dict[str, Any] | None = None,
    motor_hours_every_n_steps: int | None = None,
) -> list[Measurement]:
    """Выполнить один шаг сценария: записать измерения и прогнать мониторинг.

    На шаге случайно выбираются 0–2 критичных параметра (детерминированный seed
    из Settings); первый шаг — все параметры в норме. В окно имитации обрыва одна
    единица не пишет измерения. Коммитит сессию. Если в шаге нет известного
    оборудования или шагов нет — возвращает [] и не сдвигает состояние.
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

    settings = get_settings()
    if motor_hours_every_n_steps is None:
        motor_hours_every_n_steps = getattr(
            settings, "motor_hours_every_n_steps", MOTOR_HOURS_EVERY_N_STEPS
        )
    seed = int(getattr(settings, "simulator_seed", DEFAULT_SIMULATOR_SEED))
    outage_every = int(
        getattr(settings, "simulator_outage_every_n_steps", OUTAGE_EVERY_N_STEPS)
    )
    outage_duration = int(
        getattr(settings, "simulator_outage_duration_steps", OUTAGE_DURATION_STEPS)
    )
    every = max(motor_hours_every_n_steps, 1)
    measured_at = utcnow()
    write_motor_hours = state.step_index % every == 0

    outage_serial = _outage_serial(
        state.step_index, targets, seed, outage_every, outage_duration
    )
    regulations_by_type = _regulations_by_type(db, targets)

    # Кандидаты в crit: только записываемые параметры с crit-порогом, кроме motor_hours.
    candidates: list[tuple[str, str, Regulation]] = []
    for equipment, values in targets:
        if equipment.serial_no == outage_serial:
            continue
        regulations = regulations_by_type.get(equipment.type, {})
        for parameter in values:
            if parameter in _NON_CRIT_PARAMETERS:
                continue
            regulation = regulations.get(parameter)
            if regulation is None:
                continue
            if regulation.crit_min is None and regulation.crit_max is None:
                continue
            candidates.append((equipment.serial_no, parameter, regulation))

    rng = random.Random(seed * 1_000_003 + state.step_index)
    chosen_crit: set[tuple[str, str]] = set()
    if state.step_index > 0 and candidates:
        count = min(rng.randint(0, MAX_CRIT_PARAMETERS_PER_STEP), len(candidates))
        chosen_crit = {
            (serial_no, parameter)
            for serial_no, parameter, _ in rng.sample(candidates, count)
        }

    created: list[Measurement] = []
    for equipment, values in targets:
        serial_no = equipment.serial_no
        if outage_serial is not None and serial_no == outage_serial:
            logger.info(
                "Симулятор: имитация обрыва связи — %s не пишет измерения (шаг %s)",
                serial_no,
                state.step_index + 1,
            )
            continue
        regulations = regulations_by_type.get(equipment.type, {})
        for parameter, raw_value in values.items():
            if parameter == "motor_hours" and not write_motor_hours:
                continue
            base_value = float(raw_value)
            regulation = regulations.get(parameter)
            if parameter == "motor_hours":
                value = base_value
            elif regulation is not None:
                if (serial_no, parameter) in chosen_crit:
                    value = _crit_value(regulation)
                elif classify_status(base_value, regulation) == "ok":
                    value = base_value
                else:
                    value = _ok_value(regulation, base_value)
                if (
                    (serial_no, parameter) not in chosen_crit
                    and classify_status(value, regulation) != "ok"
                ):
                    value = _ok_value(regulation, base_value)
            else:
                value = base_value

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
        "Симулятор: шаг %s phase=%s единиц=%s измерений=%s crit=%s%s",
        state.step_index,
        step.get("phase", "?"),
        len(targets),
        len(created),
        sorted(chosen_crit),
        f" обрыв={outage_serial}" if outage_serial else "",
    )
    return created


def run_simulator_step(
    db: Session, scenario: dict[str, Any] | None = None
) -> list[Measurement]:
    """Один ручной шаг симулятора (кнопка «Следующий шаг») с общим состоянием."""
    if scenario is None:
        scenario = load_scenario()
    with _state_lock:
        return simulator_step(db, _default_state, scenario=scenario)


def _run_step_once(state: SimulatorState, scenario: dict[str, Any]) -> list[Measurement]:
    """Один шаг в собственной сессии (для фонового цикла)."""

    def _step() -> list[Measurement]:
        with _state_lock:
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
    state = _default_state
    if scenario is None:
        scenario = load_scenario()
    while True:
        try:
            await asyncio.to_thread(_run_step_once, state, scenario)
        except Exception:
            logger.exception("Ошибка шага симулятора")
        await asyncio.sleep(interval_seconds)
