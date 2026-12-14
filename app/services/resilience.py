"""Повторные попытки при временной блокировке SQLite."""
import logging
import time
from collections.abc import Callable
from typing import TypeVar

from sqlalchemy.exc import OperationalError

logger = logging.getLogger(__name__)

T = TypeVar("T")

RETRY_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 0.25


def is_locked_error(error: BaseException) -> bool:
    """True, если ошибка — временная блокировка SQLite."""
    return "database is locked" in str(error).lower()


def run_with_lock_retry(
    operation: Callable[[], T],
    *,
    attempts: int = RETRY_ATTEMPTS,
    delay: float = RETRY_DELAY_SECONDS,
    description: str = "SQLite write",
    on_retry: Callable[[], None] | None = None,
) -> T:
    """Выполнить операцию, повторяя её при OperationalError «database is locked».

    Другие ошибки и исчерпание попыток пробрасываются наружу. on_retry
    вызывается перед паузой (например, db.rollback()).
    """
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except OperationalError as error:
            if not is_locked_error(error) or attempt == attempts:
                raise
            logger.warning(
                "%s: база заблокирована (попытка %s/%s), пауза %.2f с",
                description,
                attempt,
                attempts,
                delay,
            )
            if on_retry is not None:
                on_retry()
            time.sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover
