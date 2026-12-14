"""Роутер демо-режима (доступен только при DEMO_MODE=true)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.services.demo import ensure_demo_mode, reset_demo_data, trigger_accident

router = APIRouter(prefix="/api", tags=["demo"])


@router.post("/demo/reset")
def demo_reset(
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> dict[str, str]:
    """Очистить измерения, задачи и историю ТО, затем пересеять синтетику."""
    ensure_demo_mode()
    reset_demo_data(db)
    return {"status": "ok"}


@router.post("/demo/accident")
def demo_accident(
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> dict[str, str]:
    """Записать crit-измерение давления по первому насосу и прогнать мониторинг."""
    ensure_demo_mode()
    trigger_accident(db)
    return {"status": "ok"}
