"""Тесты фоновых задач и lifespan (Этап 7): A3."""
import asyncio
import logging

import pytest
from fastapi import FastAPI

from app import main as app_main
from app.services import retention, simulator


class _DummySession:
    """Минимальная замена SessionLocal для startup-кода lifespan."""

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def commit(self) -> None:
        pass


def _patch_startup(monkeypatch) -> None:
    """Отвязать lifespan от реальной БД и автоседа."""
    monkeypatch.setattr(app_main.Base.metadata, "create_all", lambda *args, **kwargs: None)
    monkeypatch.setattr(app_main, "SessionLocal", _DummySession)
    monkeypatch.setattr(app_main, "seed_if_empty", lambda db: None)
    monkeypatch.setattr(app_main, "seed_measurements_history_if_empty", lambda db: 0)
    monkeypatch.setattr(app_main, "seed_measurements_if_empty", lambda db: None)
    monkeypatch.setattr(app_main, "close_stale_tasks", lambda db: 0)
    monkeypatch.setattr(app_main, "purge_old_measurements", lambda db: 0)


def _recording_loop(name, started, stopped):
    async def _loop() -> None:
        started.append(name)
        try:
            await asyncio.Event().wait()
        finally:
            stopped.append(name)

    return _loop


def test_lifespan_fails_fast_in_production_with_default_api_key(monkeypatch):
    """T-SEC1: APP_ENV=production + дефолтный API_KEY → ошибка старта."""
    _patch_startup(monkeypatch)
    monkeypatch.setattr(app_main.settings, "app_env", "production")
    monkeypatch.setattr(app_main.settings, "api_key", "change-me-in-render")

    async def _run() -> None:
        async with app_main.lifespan(FastAPI()):
            pass

    with pytest.raises(RuntimeError, match="API_KEY"):
        asyncio.run(_run())


def test_lifespan_allows_production_with_custom_api_key(monkeypatch):
    """T-SEC2: production с собственным API_KEY стартует штатно."""
    _patch_startup(monkeypatch)
    started: list[str] = []
    stopped: list[str] = []
    monkeypatch.setattr(app_main, "retention_loop", _recording_loop("retention", started, stopped))
    monkeypatch.setattr(app_main, "simulator_loop", _recording_loop("simulator", started, stopped))
    monkeypatch.setattr(app_main.settings, "app_env", "production")
    monkeypatch.setattr(app_main.settings, "api_key", "custom-secret-key")
    monkeypatch.setattr(app_main.settings, "demo_mode", False)

    async def _run() -> None:
        async with app_main.lifespan(FastAPI()):
            await asyncio.sleep(0)
            assert started == ["retention"]

    asyncio.run(_run())
    assert stopped == ["retention"]


def test_lifespan_starts_retention_and_simulator(monkeypatch):
    """T-LIFE1: retention всегда, simulator при DEMO_MODE=true."""
    _patch_startup(monkeypatch)
    started: list[str] = []
    stopped: list[str] = []
    monkeypatch.setattr(app_main, "retention_loop", _recording_loop("retention", started, stopped))
    monkeypatch.setattr(app_main, "simulator_loop", _recording_loop("simulator", started, stopped))
    monkeypatch.setattr(app_main.settings, "demo_mode", True)

    async def _run() -> None:
        async with app_main.lifespan(FastAPI()):
            await asyncio.sleep(0)
            assert set(started) == {"retention", "simulator"}
            assert app_main.get_background_status() == {
                "retention": "running",
                "simulator": "running",
            }

    asyncio.run(_run())
    assert set(stopped) == {"retention", "simulator"}
    assert app_main.get_background_status() == {
        "retention": "stopped",
        "simulator": "stopped",
    }


def test_lifespan_skips_simulator_without_demo_mode(monkeypatch):
    """T-LIFE2: при DEMO_MODE=false симулятор не запускается."""
    _patch_startup(monkeypatch)
    started: list[str] = []
    stopped: list[str] = []
    monkeypatch.setattr(app_main, "retention_loop", _recording_loop("retention", started, stopped))
    monkeypatch.setattr(app_main, "simulator_loop", _recording_loop("simulator", started, stopped))
    monkeypatch.setattr(app_main.settings, "demo_mode", False)

    async def _run() -> None:
        async with app_main.lifespan(FastAPI()):
            await asyncio.sleep(0)
            assert started == ["retention"]
            assert app_main.get_background_status() == {
                "retention": "running",
                "simulator": "stopped",
            }

    asyncio.run(_run())
    assert stopped == ["retention"]
    assert app_main.get_background_status() == {
        "retention": "stopped",
        "simulator": "stopped",
    }


def test_retention_loop_logs_error_and_continues(monkeypatch, caplog):
    """T-LIFE3: ошибка очистки логируется, цикл не падает."""
    calls: list[int] = []

    def failing_purge() -> int:
        calls.append(1)
        raise RuntimeError("boom")

    monkeypatch.setattr(retention, "_purge_once", failing_purge)

    async def _run() -> None:
        task = asyncio.create_task(retention.retention_loop(interval_seconds=0))
        for _ in range(5):
            await asyncio.sleep(0.01)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    with caplog.at_level(logging.ERROR, logger="app.services.retention"):
        asyncio.run(_run())

    assert len(calls) >= 2
    assert "Ошибка фоновой задачи retention" in caplog.text


def test_simulator_loop_logs_error_and_continues(monkeypatch, caplog):
    """T-LIFE4: ошибка шага симулятора логируется, цикл не падает."""

    def failing_step(state, scenario) -> list:
        raise RuntimeError("boom")

    monkeypatch.setattr(simulator, "_run_step_once", failing_step)

    async def _run() -> None:
        task = asyncio.create_task(simulator.simulator_loop(interval_seconds=0))
        for _ in range(5):
            await asyncio.sleep(0.01)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

    with caplog.at_level(logging.ERROR, logger="app.services.simulator"):
        asyncio.run(_run())

    assert "Ошибка шага симулятора" in caplog.text
