"""Тесты инфраструктуры БД: WAL-режим и пересоздание схемы через --reset."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine

from app.database import apply_sqlite_pragmas

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INIT_DB = PROJECT_ROOT / "scripts" / "init_db.py"


def test_file_sqlite_uses_wal(tmp_path):
    """Для файловой SQLite включается PRAGMA journal_mode=WAL."""
    db_path = tmp_path / "wal.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    apply_sqlite_pragmas(engine)
    try:
        with engine.connect() as connection:
            mode = connection.exec_driver_sql("PRAGMA journal_mode").scalar()
    finally:
        engine.dispose()

    assert str(mode).lower() == "wal"


def test_file_sqlite_uses_busy_timeout(tmp_path):
    """Для файловой SQLite включается PRAGMA busy_timeout=5000."""
    db_path = tmp_path / "busy.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    apply_sqlite_pragmas(engine)
    try:
        with engine.connect() as connection:
            timeout = connection.exec_driver_sql("PRAGMA busy_timeout").scalar()
    finally:
        engine.dispose()

    assert int(timeout) == 5000


def test_file_sqlite_enables_foreign_keys(tmp_path):
    """Для файловой SQLite включается PRAGMA foreign_keys=ON."""
    db_path = tmp_path / "fk.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}")
    apply_sqlite_pragmas(engine)
    try:
        with engine.connect() as connection:
            enabled = connection.exec_driver_sql("PRAGMA foreign_keys").scalar()
    finally:
        engine.dispose()

    assert int(enabled) == 1


def test_memory_sqlite_enables_foreign_keys():
    """PRAGMA foreign_keys=ON применяется и к in-memory SQLite."""
    from sqlalchemy.pool import StaticPool

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    apply_sqlite_pragmas(engine)
    try:
        with engine.connect() as connection:
            enabled = connection.exec_driver_sql("PRAGMA foreign_keys").scalar()
    finally:
        engine.dispose()

    assert int(enabled) == 1


def test_init_db_reset_recreates_schema(tmp_path):
    """--reset удаляет старые таблицы и создаёт схему SPEC 0.3 (+ equipment.site)."""
    db_path = tmp_path / "reset.db"
    connection = sqlite3.connect(db_path)
    # Устаревшая схема: нет колонки site (create_all её не добавит)
    connection.execute("CREATE TABLE equipment (id INTEGER, legacy TEXT)")
    connection.commit()
    connection.close()

    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db_path.as_posix()}"}
    result = subprocess.run(
        [sys.executable, str(INIT_DB), "--reset"],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert "DB initialized and seeded." in result.stdout

    connection = sqlite3.connect(db_path)
    try:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(equipment)")]
        rows = connection.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
    finally:
        connection.close()

    assert "legacy" not in columns
    assert "site" in columns
    assert "role" in columns
    assert rows == 5
