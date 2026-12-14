"""Retention измерений: удаление показаний старше RETENTION_HOURS (SPEC 2, NFR)."""
import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Measurement
from app.models.common import utcnow
from app.services.resilience import run_with_lock_retry

logger = logging.getLogger(__name__)

# Период фоновой проверки задаётся в Settings (retention_interval_seconds)
PURGE_BATCH_SIZE = 1000


def purge_old_measurements(
    db: Session,
    retention_hours: int | None = None,
    batch_size: int = PURGE_BATCH_SIZE,
) -> int:
    """Удалить измерения старше retention_hours (по умолчанию из настроек).

    Удаление идёт батчами, чтобы не держать длинную блокировку SQLite.
    Задачи и историю ТО не затрагивает. Коммитит после каждого батча и
    возвращает число удалённых строк.
    """
    if retention_hours is None:
        retention_hours = get_settings().effective_retention_hours
    hours = retention_hours
    cutoff = utcnow() - timedelta(hours=hours)
    removed = 0
    while True:
        ids = list(
            db.scalars(
                select(Measurement.id)
                .where(Measurement.measured_at < cutoff)
                .limit(batch_size)
            )
        )
        if not ids:
            break
        db.execute(delete(Measurement).where(Measurement.id.in_(ids)))
        db.commit()
        removed += len(ids)
        if len(ids) < batch_size:
            break
    if removed:
        logger.info("Retention: удалено измерений старше %s ч: %s", hours, removed)
    return removed


def _purge_once() -> int:
    """Очистка в отдельной сессии (для фоновой задачи)."""

    def _purge() -> int:
        with SessionLocal() as db:
            return purge_old_measurements(db)

    return run_with_lock_retry(_purge, description="retention")


async def retention_loop(interval_seconds: int | None = None) -> None:
    """Фоновая задача retention: периодически удаляет устаревшие измерения."""
    if interval_seconds is None:
        interval_seconds = get_settings().retention_interval_seconds
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await asyncio.to_thread(_purge_once)
        except Exception:
            logger.exception("Ошибка фоновой задачи retention")
