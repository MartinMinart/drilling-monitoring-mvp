"""Точка входа FastAPI-приложения «Цифровая буровая» (MVP)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import __version__
from app.config import get_settings

settings = get_settings()
templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Жизненный цикл: здесь позже будет автосед и фоновый симулятор."""
    # Этап 2: create_all + автосед из data/synthetic
    # Этап 6: запуск фонового симулятора при DEMO_MODE=true
    yield
    # Этап 6: остановка фонового симулятора


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="MVP мониторинга насосного оборудования буровой установки.",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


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