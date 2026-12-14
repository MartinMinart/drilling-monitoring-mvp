"""Локальная инициализация БД: создать таблицы и засеять синтетику.

Запуск из корня репозитория:

    python scripts/init_db.py
    python -m scripts.init_db
"""
import sys
from pathlib import Path

# Позволяет запускать файл напрямую: sys.path[0] тогда указывает на scripts/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app.models  # noqa: E402,F401  (регистрирует модели в metadata)
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.services.seed import seed_if_empty  # noqa: E402


def main() -> None:
    """Создать таблицы и засеять БД синтетикой."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    print("DB initialized and seeded.")


if __name__ == "__main__":
    main()
