"""Генерация синтетической истории измерений за 30 дней (720 почасовых точек).

Запуск из корня репозитория:

    python scripts/generate_history.py

Результат детерминирован (seed) и сохраняется в
data/synthetic/measurements_history.json: для всех единиц оборудования и всех
их активных параметров (по регламентам). Зависимостей, кроме стандартной
библиотеки, нет.
"""
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "synthetic"
OUT_PATH = DATA_DIR / "measurements_history.json"
POINTS = 30 * 24
STEP_HOURS = 1
SEED = 20261214

# Начальная наработка по серийному номеру (монотонный рост +1 ч/час)
MOTOR_HOURS_START = {
    "SN-001": 1200.0,
    "SN-002": 800.0,
    "SN-003": 600.0,
    "SN-004": 650.0,
    "SN-005": 400.0,
}


def _load_json(name: str):
    """Прочитать синтетический JSON из data/synthetic."""
    with (DATA_DIR / name).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def _normal_series(regulation: dict, rng: random.Random, phase: float) -> list[float]:
    """Сгенерировать 720 точек в пределах нормы (ниже warn-порогов)."""
    warn_min = regulation.get("warn_min")
    warn_max = regulation.get("warn_max")
    crit_min = regulation.get("crit_min")
    crit_max = regulation.get("crit_max")

    if warn_min is not None and warn_max is not None:
        base = (warn_min + warn_max) / 2.0
        amplitude = abs(warn_max - warn_min) * 0.18
        low = warn_min + abs(warn_max - warn_min) * 0.08
        high = warn_max - abs(warn_max - warn_min) * 0.08
    elif warn_min is not None:
        base = warn_min + max(abs(warn_min) * 0.5, 0.05)
        amplitude = max(abs(warn_min) * 0.1, 0.01)
        low = warn_min + max(abs(warn_min) * 0.08, 0.005)
        high = max(base + amplitude * 1.5, low + 0.001)
    elif warn_max is not None:
        base = warn_max * 0.8
        amplitude = abs(warn_max) * 0.08
        low = min(base - amplitude * 1.5, warn_max * 0.5)
        high = warn_max * 0.92
    else:
        base = 1.0
        amplitude = 0.1
        low = 0.5
        high = 1.5

    # Критические пороги не должны быть пересечены даже при округлении.
    if crit_min is not None:
        low = max(low, crit_min + max(abs(crit_min) * 0.03, 0.001))
    if crit_max is not None:
        high = min(high, crit_max - abs(crit_max) * 0.03)
    if low > high:
        low = high

    values: list[float] = []
    for index in range(POINTS):
        wave = math.sin(index / 19.0 + phase) * amplitude
        noise = rng.uniform(-amplitude * 0.25, amplitude * 0.25)
        value = min(max(base + wave + noise, low), high)
        values.append(round(value, 2))
    return values


def build_document() -> dict:
    """Собрать историю для всех единиц и их активных параметров."""
    equipment = _load_json("equipment.json")
    regulations = _load_json("regulations.json")
    by_type: dict[str, list[dict]] = {}
    for regulation in regulations:
        by_type.setdefault(regulation["equipment_type"], []).append(regulation)

    document_equipment: dict[str, dict[str, list[float]]] = {}
    for item in equipment:
        serial_no = item["serial_no"]
        equipment_type = item["type"]
        series: dict[str, list[float]] = {}
        for reg_index, regulation in enumerate(by_type.get(equipment_type, [])):
            parameter = regulation["parameter"]
            if parameter == "motor_hours":
                start = MOTOR_HOURS_START.get(serial_no, 1000.0)
                series[parameter] = [
                    round(start + STEP_HOURS * index, 2) for index in range(POINTS)
                ]
            else:
                rng = random.Random(f"{SEED}:{serial_no}:{parameter}")
                series[parameter] = _normal_series(regulation, rng, reg_index * 0.7)
        document_equipment[serial_no] = series

    return {
        "step_hours": STEP_HOURS,
        "points": POINTS,
        "equipment": document_equipment,
    }


def main() -> None:
    """Сгенерировать JSON-файл истории измерений."""
    document = build_document()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(document, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")
    total = sum(
        len(values)
        for series in document["equipment"].values()
        for values in series.values()
    )
    series_count = sum(len(series) for series in document["equipment"].values())
    print(
        f"Generated {total} points "
        f"({len(document['equipment'])} units x {series_count} series, "
        f"{POINTS} points each) -> {OUT_PATH}"
    )


if __name__ == "__main__":
    main()
