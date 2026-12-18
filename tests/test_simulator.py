"""Тесты симулятора (Этап 6): T-SIM1..T-SIM5."""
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

ALL_PARAMETERS = {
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


def _motor_hours_by_equipment(db):
    rows = db.scalars(
        select(Measurement)
        .where(Measurement.parameter == "motor_hours")
        .order_by(Measurement.id)
    ).all()
    grouped: dict[int, list[float]] = {}
    for row in rows:
        grouped.setdefault(row.equipment_id, []).append(row.value)
    return grouped


def test_simulator_step_creates_measurements_and_changes_status(seed_minimal):
    """T-SIM1: шаг пишет все значения обеих единиц сценария и даёт ok первому."""
    state = SimulatorState()
    created = simulator_step(seed_minimal, state)

    assert len(created) == 2 * 13  # SN-001 и SN-002 в seed_minimal × 13 параметров
    assert state.step_index == 1
    assert {item.parameter for item in created} == ALL_PARAMETERS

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
    assert any(
        task.priority == "urgent"
        and task.status == "created"
        and task.parameter == "pressure_discharge"
        for task in tasks
    )


def test_simulator_motor_hours_monotonic_and_rare(seed_minimal):
    """T-SIM3: motor_hours растёт монотонно по каждой единице и пишется раз в N шагов."""
    state = SimulatorState()
    for _ in range(MOTOR_HOURS_EVERY_N_STEPS * 2):
        simulator_step(seed_minimal, state)

    grouped = _motor_hours_by_equipment(seed_minimal)
    assert set(grouped) == {1, 2}
    for values in grouped.values():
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

    grouped = _motor_hours_by_equipment(seed_minimal)
    assert set(grouped) == {1, 2}
    for values in grouped.values():
        assert len(values) == 2
        assert values[0] < values[1]


def test_simulator_missing_equipment_does_nothing(seed_minimal):
    """T-SIM4: если оборудования из сценария нет, шаг не падает."""
    scenario = {
        "steps": [
            {
                "phase": "ok",
                "values": {"NOPE": {"pressure_discharge": 30.0}},
            }
        ]
    }
    state = SimulatorState()

    created = simulator_step(seed_minimal, state, scenario=scenario)

    assert created == []
    assert state.step_index == 0
