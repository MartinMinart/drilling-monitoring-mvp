"""Тесты симулятора (Этапы 6, 8.4): T-SIM1..T-SIM9."""
from types import SimpleNamespace

from sqlalchemy import select

from app.config import Settings
from app.models import Equipment, MaintenanceTask, Measurement
from app.services import simulator
from app.services.monitoring import classify_status, equipment_status, find_regulation
from app.services.seed import seed_if_empty
from app.services.simulator import (
    MOTOR_HOURS_EVERY_N_STEPS,
    OUTAGE_DURATION_STEPS,
    OUTAGE_EVERY_N_STEPS,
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


def _crit_parameters(db, created):
    """Множество (serial_no, parameter) среди созданных измерений со статусом crit."""
    crit: set[tuple[str, str]] = set()
    for measurement in created:
        equipment = db.get(Equipment, measurement.equipment_id)
        if equipment is None:
            continue
        regulation = find_regulation(db, equipment.type, measurement.parameter)
        if regulation is None:
            continue
        if classify_status(measurement.value, regulation) == "crit":
            crit.add((equipment.serial_no, measurement.parameter))
    return crit


def test_simulator_step_creates_measurements_and_changes_status(seed_minimal):
    """T-SIM1: первый шаг пишет все значения обеих единиц сценария и даёт ok первой."""
    state = SimulatorState()
    created = simulator_step(seed_minimal, state)

    assert len(created) == 2 * 13  # SN-001 и SN-002 в seed_minimal × 13 параметров
    assert state.step_index == 1
    assert {item.parameter for item in created} == ALL_PARAMETERS

    equipment = seed_minimal.get(Equipment, 1)
    status, _ = equipment_status(seed_minimal, equipment)
    assert status == "ok"


def test_simulator_first_step_all_ok(seed_minimal):
    """T-SIM1b: на первом шаге все параметры обеих единиц — в норме, без unknown."""
    state = SimulatorState()
    simulator_step(seed_minimal, state)

    for equipment in seed_minimal.scalars(select(Equipment)):
        assert equipment_status(seed_minimal, equipment) == ("ok", [])


def test_simulator_reaches_crit_and_creates_urgent_task(seed_minimal):
    """T-SIM2: случайный crit-шаг создаёт urgent-задачу (0–2 crit, не все параметры)."""
    state = SimulatorState()
    found = False
    for _ in range(20):
        created = simulator_step(seed_minimal, state)
        crit = _crit_parameters(seed_minimal, created)
        assert len(crit) <= 2
        if not crit:
            continue
        found = True
        assert len(crit) < len(created)
        urgent = list(
            seed_minimal.scalars(
                select(MaintenanceTask).where(MaintenanceTask.priority == "urgent")
            )
        )
        assert urgent
        crit_pairs = set(crit)
        for task in urgent:
            equipment = seed_minimal.get(Equipment, task.equipment_id)
            assert equipment is not None
            assert (equipment.serial_no, task.parameter) in crit_pairs
        break
    assert found


def test_simulator_random_crit_zero_to_two_not_all_units(db_session):
    """T-SIM2b: на шаге 0–2 crit-параметра среди 5 единиц, не все насосы красные."""
    seed_if_empty(db_session)
    scenario = load_scenario()
    state = SimulatorState()
    saw_crit = False
    equipment_count = len(db_session.scalars(select(Equipment)).all())
    assert equipment_count == 5

    for _ in range(15):
        created = simulator_step(db_session, state, scenario=scenario)
        assert created
        crit = _crit_parameters(db_session, created)
        assert len(crit) <= 2
        crit_equipment = {serial for serial, _ in crit}
        assert len(crit_equipment) <= 2
        assert len(crit_equipment) < equipment_count
        if crit:
            saw_crit = True
        for measurement in created:
            equipment = db_session.get(Equipment, measurement.equipment_id)
            pair = (equipment.serial_no, measurement.parameter)
            regulation = find_regulation(
                db_session, equipment.type, measurement.parameter
            )
            if regulation is None or pair in crit:
                continue
            assert classify_status(measurement.value, regulation) != "crit"
    assert saw_crit


def test_simulator_crit_sequence_is_deterministic(seed_minimal):
    """T-SIM2c: одинаковый seed даёт одинаковую последовательность crit-статусов."""

    def run_sequence():
        state = SimulatorState()
        sequence = []
        for _ in range(8):
            created = simulator_step(seed_minimal, state)
            sequence.append(frozenset(_crit_parameters(seed_minimal, created)))
        return sequence

    assert run_sequence() == run_sequence()


def test_simulator_periodic_outage_skips_one_unit(seed_minimal):
    """T-SIM2d: в окно имитации обрыва одна единица не пишет измерения."""
    state = SimulatorState()
    first_created = simulator_step(seed_minimal, state)
    assert {item.equipment_id for item in first_created} == {1, 2}

    outage_start = OUTAGE_EVERY_N_STEPS - OUTAGE_DURATION_STEPS
    while state.step_index < outage_start:
        simulator_step(seed_minimal, state)

    written_during_outage = None
    for _ in range(OUTAGE_DURATION_STEPS):
        created = simulator_step(seed_minimal, state)
        written = {item.equipment_id for item in created}
        assert len(written) == 1
        assert written < {1, 2}
        if written_during_outage is None:
            written_during_outage = written
        assert written == written_during_outage

    after = simulator_step(seed_minimal, state)
    assert {item.equipment_id for item in after} == {1, 2}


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


def test_simulator_settings_defaults():
    """T-SIM6: интервал по умолчанию 120 с, seed по умолчанию 42."""
    fields = Settings.model_fields
    assert fields["simulator_interval_seconds"].default == 120
    assert fields["simulator_seed"].default == 42
