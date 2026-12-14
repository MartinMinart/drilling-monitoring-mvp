"""CLI-симулятор динамики: проигрывает сценарий измерений локально.

Запуск из корня репозитория:

    python scripts/simulate_dynamics.py --steps 6 --interval 0
    python -m scripts.simulate_dynamics --steps 10 --interval 2
"""
import argparse
import sys
import time
from pathlib import Path

# Позволяет запускать файл напрямую: sys.path[0] тогда указывает на scripts/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: E402,F401  (регистрирует модели в metadata)
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.services.seed import seed_if_empty, seed_measurements_if_empty  # noqa: E402
from app.services.simulator import (  # noqa: E402
    SimulatorState,
    load_scenario,
    simulator_step,
)


def simulate(steps: int, interval: float) -> int:
    """Проиграть steps шагов сценария с паузой interval секунд."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
        seed_measurements_if_empty(db)

    scenario = load_scenario()
    state = SimulatorState()
    for index in range(steps):
        with SessionLocal() as db:
            created = simulator_step(db, state, scenario=scenario)
        params = ", ".join(f"{item.parameter}={item.value:g}" for item in created)
        print(f"step {index + 1}/{steps}: {len(created)} measurements ({params})")
        if index + 1 < steps and interval > 0:
            time.sleep(interval)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Симулятор динамики бурового насоса")
    parser.add_argument("--steps", type=int, default=10, help="число шагов сценария")
    parser.add_argument(
        "--interval",
        type=float,
        default=5.0,
        help="пауза между шагами, секунд (0 — без паузы)",
    )
    args = parser.parse_args()
    return simulate(args.steps, args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
