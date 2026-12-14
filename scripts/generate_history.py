"""Генерация синтетической истории измерений за 30 дней (720 почасовых точек).

Запуск из корня репозитория:

    python scripts/generate_history.py

Результат детерминирован (seed) и сохраняется в
data/synthetic/measurements_history.json. Зависимостей, кроме стандартной
библиотеки, нет.
"""
import json
import math
import random
from pathlib import Path

OUT_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "synthetic" / "measurements_history.json"
)
POINTS = 30 * 24
SEED = 20261214
MOTOR_HOURS_START = 1200.0


def _noise(rng: random.Random, amplitude: float) -> float:
    """Случайное отклонение в диапазоне [-amplitude, amplitude]."""
    return rng.uniform(-amplitude, amplitude)


def build_series() -> dict[str, list[float]]:
    """Собрать 720 почасовых точек по каждому из четырёх параметров."""
    rng = random.Random(SEED)
    pressure: list[float] = []
    temperature: list[float] = []
    vibration: list[float] = []
    motor_hours: list[float] = []

    for index in range(POINTS):
        progress = index / (POINTS - 1)

        # Давление: 30-45 бар, к концу месяца плавный рост до 46-48,
        # два поздних выброса выше crit_max=50 задаются ниже.
        late_drift = max(0.0, (progress - 0.85) / 0.15) * 8.0
        pressure_value = 33.0 + 5.0 * progress + late_drift
        pressure_value += 2.0 * math.sin(index / 24 * math.pi / 3.5) + _noise(rng, 1.5)
        pressure.append(round(min(max(pressure_value, 30.0), 48.0), 2))

        # Температура: 45-65 °C; редкие пики задаются ниже.
        temperature_value = 54.0 + 7.0 * math.sin(index / 31.0) + _noise(rng, 2.5)
        temperature.append(round(min(max(temperature_value, 45.0), 66.0), 2))

        # Вибрация: 2-6 мм/с; редкие пики задаются ниже.
        vibration_value = 3.8 + 1.2 * math.sin(index / 11.0) + _noise(rng, 0.8)
        vibration.append(round(min(max(vibration_value, 2.0), 6.0), 2))

        # Моточасы: строго монотонный рост 1200 -> 1919 (+1 ч в час).
        motor_hours.append(round(MOTOR_HOURS_START + index, 2))

    # Редкие пики: 2 по давлению, 2 по температуре, 2 по вибрации.
    pressure[640] = 52.5
    pressure[700] = 54.0
    temperature[310] = 82.0
    temperature[675] = 74.0
    vibration[351] = 12.0
    vibration[648] = 9.2

    return {
        "pressure": pressure,
        "temperature": temperature,
        "vibration": vibration,
        "motor_hours": motor_hours,
    }


def build_document() -> dict:
    """Документ синтетики: привязка к насосу, шаг и ряды значений."""
    return {
        "equipment_serial": "SN-001",
        "step_hours": 1,
        "points": POINTS,
        "series": build_series(),
    }


def main() -> None:
    """Сгенерировать JSON-файл истории измерений."""
    document = build_document()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    total = sum(len(values) for values in document["series"].values())
    print(f"Generated {total} points ({document['points']} x 4) -> {OUT_PATH}")


if __name__ == "__main__":
    main()
