"""Подключение к БД, сессия, базовый класс моделей."""
from collections.abc import Generator

from sqlalchemy import Engine, create_engine, event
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


def apply_sqlite_pragmas(target_engine: Engine) -> None:
    """Включить foreign_keys, WAL и busy_timeout для SQLite.

    PRAGMA foreign_keys=ON включает проверку внешних ключей и ondelete=CASCADE
    (в SQLite по умолчанию выключено). WAL позволяет читать во время записи,
    busy_timeout даёт пишущему подключению подождать до 5 с вместо мгновенного
    "database is locked". Для in-memory SQLite WAL остаётся no-op (memory).
    """

    @event.listens_for(target_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


if settings.database_url.startswith("sqlite"):
    apply_sqlite_pragmas(engine)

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
