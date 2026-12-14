"""Точка входа FastAPI-приложения «Цифровая буровая» (MVP)."""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import app.models  # noqa: F401  (регистрирует модели в metadata)
from app import __version__
from app.api import demo, equipment, measurements, process, status, tasks
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.logging_config import configure_logging
from app.services.monitoring import close_stale_tasks
from app.services.retention import purge_old_measurements, retention_loop
from app.services.seed import (
    seed_if_empty,
    seed_measurements_history_if_empty,
    seed_measurements_if_empty,
)
from app.services.simulator import simulator_loop
from app.web import dashboard as web_dashboard

logger = logging.getLogger(__name__)

settings = get_settings()
configure_logging()
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Жизненный цикл: схема, автосед, stale-задачи, retention и симулятор."""
    if settings.api_key == "change-me-in-render":
        logger.warning("API_KEY имеет значение по умолчанию — задайте свой в .env/Render")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
        seeded_history = seed_measurements_history_if_empty(db)
        seed_measurements_if_empty(db)
        if seeded_history:
            logger.info("Загружена история измерений: %s точек", seeded_history)
        closed = close_stale_tasks(db)
        db.commit()
        if closed:
            logger.info("При старте закрыто задач с устаревшими данными: %s", closed)
        removed = purge_old_measurements(db)
        if removed:
            logger.info("При старте retention удалил измерений: %s", removed)

    background: list[asyncio.Task] = [
        asyncio.create_task(retention_loop(), name="retention-loop"),
    ]
    if settings.demo_mode:
        background.append(asyncio.create_task(simulator_loop(), name="simulator-loop"))
    try:
        yield
    finally:
        for task in background:
            task.cancel()
        await asyncio.gather(*background, return_exceptions=True)


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="MVP мониторинга насосного оборудования буровой установки.",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

# API-роутеры (Этап 3)
app.include_router(equipment.router)
app.include_router(measurements.router)
app.include_router(tasks.router)
app.include_router(status.router)
app.include_router(process.router)
app.include_router(demo.router)

# Web-роутеры: дашборд, карточка оборудования, UI-демо (Этап 5)
app.include_router(web_dashboard.router)


@app.get("/health", tags=["system"])
def health() -> dict:
    """Проверка живости сервиса (используется Render healthCheck)."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "env": settings.app_env,
        "demo_mode": settings.demo_mode,
    }


@app.get("/", response_class=HTMLResponse, tags=["web"])
def index(request: Request) -> HTMLResponse:
    """Корневая страница со ссылками на сервис и дашборд."""
    return templates.TemplateResponse(
        request,
        "placeholder.html",
        {"request": request, "title": settings.app_name},
    )
