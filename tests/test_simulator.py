"""Тесты симулятора (Этап 6): T-SIM1..T-SIM4."""
from types import SimpleNamespace

from sqlalchemy import select

from app.models import Equipment, MaintenanceTask, Measurement
from app.services import simulator
from app.services.monitoring import equipment_status
from app.services.simulator import (
    MOTOR_HOURS_EVERY_N_STEPS,
    SimulatorState,
    load_scenario,
    simulator_step,
)


def test_simulator_step_creates_measurements_and_changes_status(seed_minimal):
    """T-SIM1: один шаг пишет измерения по сценарию и переводит статус в ok."""
    state = SimulatorState()
    created = simulator_step(seed_minimal, state)

    assert len(created) == 4
    assert state.step_index == 1
    assert {item.parameter for item in created} == {
        "pressure",
        "temperature",
        "vibration",
        "motor_hours",
    }

    equipment = seed_minimal.get(Equipment, 1)
    status, _ = equipment_status(seed_minimal, equipment)
    assert status == "ok"


def test_simulator_reaches_crit_and_creates_urgent_task(seed_minimal):
    """T-SIM2: проход сценария до фазы crit создаёт urgent-задачу."""
    state = SimulatorState()
    scenario = load_scenario()
    steps = scenario["steps"]
    crit_index = next(index for index, step in enumerate(steps) if step["phase"] == "crit")

    for _ in range(crit_index + 1):
        simulator_step(seed_minimal, state, scenario=scenario)

    tasks = list(seed_minimal.scalars(select(MaintenanceTask)))
    assert any(task.priority == "urgent" and task.status == "created" for task in tasks)


def test_simulator_motor_hours_monotonic_and_rare(seed_minimal):
    """T-SIM3: motor_hours растёт монотонно и пишется раз в N шагов."""
    state = SimulatorState()
    for _ in range(MOTOR_HOURS_EVERY_N_STEPS * 2):
        simulator_step(seed_minimal, state)

    values = list(
        seed_minimal.scalars(
            select(Measurement.value)
            .where(Measurement.parameter == "motor_hours")
            .order_by(Measurement.id)
        )
    )
    assert len(values) == 2
    assert values[0] < values[1]


def test_simulator_motor_hours_step_from_settings(seed_minimal, monkeypatch):
    """T-SIM5: частота motor_hours берётся из Settings."""
    monkeypatch.setattr(
        simulator,
        "get_settings",
        lambda: SimpleNamespace(motor_hours_every_n_steps=2),
    )
    state = SimulatorState()
    for _ in range(4):
        simulator_step(seed_minimal, state)

    values = list(
        seed_minimal.scalars(
            select(Measurement.value).where(Measurement.parameter == "motor_hours")
        )
    )
    assert len(values) == 2


def test_simulator_missing_equipment_does_nothing(seed_minimal):
    """T-SIM4: если оборудования из сценария нет, шаг не падает."""
    scenario = {
        "equipment_serial": "NOPE",
        "steps": [{"phase": "ok", "values": {"pressure": 30.0}}],
    }
    state = SimulatorState()

    created = simulator_step(seed_minimal, state, scenario=scenario)

    assert created == []
