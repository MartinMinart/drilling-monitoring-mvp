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
from app.config import DEFAULT_API_KEY, get_settings
from app.database import Base, SessionLocal, engine
from app.logging_config import configure_logging
from app.services.monitoring import close_stale_tasks
from app.services.retention import purge_old_measurements, retention_loop
from app.services.seed import (
    seed_if_empty,
    seed_measurements_history_if_empty,
    seed_measurements_if_empty,
)
from app.services.simulator import reset_simulator_state, simulator_loop
from app.web import dashboard as web_dashboard

logger = logging.getLogger(__name__)

# Статус фоновых задач для /health (обновляется lifespan и done-callback)
_background_status: dict[str, str] = {"retention": "stopped", "simulator": "stopped"}

settings = get_settings()
configure_logging()
templates = Jinja2Templates(directory="app/templates")

# Security-заголовки (P1 A-02). CSP допускает inline-скрипты шаблонов и HTMX
# (unsafe-inline/unsafe-eval), а также CDN: jsDelivr (HTMX/Chart.js/Swagger/ReDoc),
# Google Fonts и favicon FastAPI для /redoc.
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "img-src 'self' data: https://fastapi.tiangolo.com; "
        "font-src 'self' data: https://fonts.gstatic.com; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}


def get_background_status() -> dict[str, str]:
    """Снимок статусов фоновых задач для /health."""
    return dict(_background_status)


def _spawn_background(name: str, coro) -> asyncio.Task:
    """Запустить фоновую задачу и отразить её статус в /health."""
    task = asyncio.create_task(coro, name=name)
    _background_status[name] = "running"

    def _mark_stopped(_task: asyncio.Task) -> None:
        _background_status[name] = "stopped"

    task.add_done_callback(_mark_stopped)
    return task


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Жизненный цикл: схема, автосед, stale-задачи, retention и симулятор."""
    _background_status.update(retention="stopped", simulator="stopped")
    if settings.app_env.lower() == "production" and settings.api_key == DEFAULT_API_KEY:
        raise RuntimeError(
            "API_KEY must be set to a non-default value when APP_ENV=production"
        )
    if settings.api_key == DEFAULT_API_KEY:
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

    reset_simulator_state()
    background: list[asyncio.Task] = [
        _spawn_background("retention", retention_loop()),
    ]
    if settings.demo_mode:
        background.append(_spawn_background("simulator", simulator_loop()))
    try:
        yield
    finally:
        for task in background:
            task.cancel()
        await asyncio.gather(*background, return_exceptions=True)
        _background_status.update(retention="stopped", simulator="stopped")


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="MVP мониторинга насосного оборудования буровой установки.",
    lifespan=lifespan,
)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Добавить security-заголовки ко всем ответам (включая ошибки и статику)."""
    response = await call_next(request)
    for header, value in SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    if settings.app_env.lower() == "production":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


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
        "background": get_background_status(),
    }


@app.get("/", response_class=HTMLResponse, tags=["web"])
def index(request: Request) -> HTMLResponse:
    """Главная страница: вводная о пилоте и ссылка на дашборд."""
    return templates.TemplateResponse(
        request,
        "placeholder.html",
        {"request": request, "title": settings.app_name},
    )
