"""Тесты устойчивости SQLite: ретраи при «database is locked»."""
import sqlite3

import pytest
from sqlalchemy.exc import OperationalError

from app.services.resilience import is_locked_error, run_with_lock_retry


def _locked_error() -> OperationalError:
    return OperationalError("stmt", {}, sqlite3.OperationalError("database is locked"))


def test_retry_succeeds_after_lock_errors():
    """T-RES1: операция повторяется и завершается успешно после блокировки."""
    calls = []

    def operation():
        calls.append(1)
        if len(calls) < 3:
            raise _locked_error()
        return "ok"

    assert run_with_lock_retry(operation, delay=0) == "ok"
    assert len(calls) == 3


def test_retry_gives_up_after_attempts():
    """T-RES2: после исчерпания попыток ошибка пробрасывается."""
    calls = []

    def operation():
        calls.append(1)
        raise _locked_error()

    with pytest.raises(OperationalError):
        run_with_lock_retry(operation, attempts=3, delay=0)
    assert len(calls) == 3


def test_non_lock_error_is_not_retried():
    """T-RES3: другие OperationalError не повторяются."""
    calls = []

    def operation():
        calls.append(1)
        raise OperationalError("stmt", {}, sqlite3.OperationalError("no such table"))

    with pytest.raises(OperationalError):
        run_with_lock_retry(operation, delay=0)
    assert len(calls) == 1


def test_on_retry_callback_called():
    """T-RES4: on_retry (rollback) вызывается перед повтором."""
    attempts = []

    def operation():
        attempts.append(1)
        if len(attempts) == 1:
            raise _locked_error()
        return 1

    rollbacks = []

    assert run_with_lock_retry(operation, delay=0, on_retry=lambda: rollbacks.append(1)) == 1
    assert rollbacks == [1]


def test_is_locked_error():
    """T-RES5: распознаётся только текст про блокировку."""
    assert is_locked_error(_locked_error())
    assert not is_locked_error(
        OperationalError("stmt", {}, sqlite3.OperationalError("no such table"))
    )
