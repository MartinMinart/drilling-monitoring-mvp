"""Подключение к БД, сессия, базовый класс моделей."""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# Для SQLite нужен check_same_thread=False (FastAPI работает в разных потоках)
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    echo=False,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей (SQLAlchemy 2.0)."""


def get_db() -> Generator[Session, None, None]:
    """Зависимость FastAPI: сессия на запрос, закрывается после."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
