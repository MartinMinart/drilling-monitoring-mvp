"""Точка входа FastAPI-приложения «Цифровая буровая» (MVP)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import app.models  # noqa: F401  (регистрирует модели в metadata)
from app import __version__
from app.api import demo, equipment, measurements, status, tasks
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.services.seed import seed_if_empty

settings = get_settings()
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Жизненный цикл: создать таблицы и засеять синтетику при старте."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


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
app.include_router(demo.router)


@app.get("/health", tags=["system"])
async def health() -> dict:
    """Проверка живости сервиса (используется Render healthCheck)."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "env": settings.app_env,
        "demo_mode": settings.demo_mode,
    }


@app.get("/", response_class=HTMLResponse, tags=["web"])
async def index(request: Request) -> HTMLResponse:
    """Корневая страница — заглушка дашборда до Этапа 5."""
    return templates.TemplateResponse(
        request,
        "placeholder.html",
        {"request": request, "title": settings.app_name},
    )


@app.get("/dashboard", response_class=HTMLResponse, tags=["web"])
async def dashboard_placeholder(request: Request) -> HTMLResponse:
    """Плейсхолдер дашборда (Этап 5 заменит на реальный)."""
    return templates.TemplateResponse(
        request,
        "placeholder.html",
        {"request": request, "title": "Дашборд (в разработке)"},
    )
