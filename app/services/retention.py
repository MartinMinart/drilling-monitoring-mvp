"""Retention измерений: удаление показаний старше RETENTION_HOURS (SPEC 2, NFR)."""
import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import Measurement
from app.models.common import utcnow

logger = logging.getLogger(__name__)

# Фоновая проверка retention раз в 10 минут (SPEC 2)
RETENTION_INTERVAL_SECONDS = 600


def purge_old_measurements(db: Session, retention_hours: int | None = None) -> int:
    """Удалить измерения старше retention_hours (по умолчанию из настроек).

    Задачи и историю ТО не затрагивает. Коммитит сессию и возвращает число
    удалённых строк.
    """
    hours = retention_hours if retention_hours is not None else get_settings().retention_hours
    cutoff = utcnow() - timedelta(hours=hours)
    result = db.execute(delete(Measurement).where(Measurement.measured_at < cutoff))
    db.commit()
    removed = int(result.rowcount or 0)
    if removed:
        logger.info("Retention: удалено измерений старше %s ч: %s", hours, removed)
    return removed


def _purge_once() -> int:
    """Очистка в отдельной сессии (для фоновой задачи)."""
    with SessionLocal() as db:
        return purge_old_measurements(db)


async def retention_loop(interval_seconds: int = RETENTION_INTERVAL_SECONDS) -> None:
    """Фоновая задача retention: периодически удаляет устаревшие измерения."""
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await asyncio.to_thread(_purge_once)
        except Exception:
            logger.exception("Ошибка фоновой задачи retention")
