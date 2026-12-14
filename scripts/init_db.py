"""Локальная инициализация БД: создать таблицы и засеять синтетику.

Запуск из корня репозитория:

    python scripts/init_db.py
    python scripts/init_db.py --reset
    python -m scripts.init_db
"""
import argparse
import sys
from pathlib import Path

# Позволяет запускать файл напрямую: sys.path[0] тогда указывает на scripts/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: E402,F401  (регистрирует модели в metadata)
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.services.seed import (  # noqa: E402
    seed_if_empty,
    seed_measurements_history_if_empty,
    seed_measurements_if_empty,
)


def init_db(reset: bool = False) -> None:
    """Создать таблицы и засеять БД.

    reset=True удаляет существующую схему — нужно после изменения моделей,
    потому что create_all не добавляет колонки в уже созданные таблицы.
    """
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
        seed_measurements_history_if_empty(db)
        seed_measurements_if_empty(db)
    print("DB initialized and seeded.")


def main() -> None:
    """Разобрать аргументы командной строки и инициализировать БД."""
    parser = argparse.ArgumentParser(description="Инициализация локальной БД синтетикой.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="удалить все таблицы и создать схему заново (данные будут потеряны)",
    )
    args = parser.parse_args()
    init_db(reset=args.reset)


if __name__ == "__main__":
    main()
