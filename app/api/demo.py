"""Роутер демо-режима (доступен только при DEMO_MODE=true)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.config import get_settings
from app.models import Equipment, MaintenanceHistory, MaintenanceTask, Measurement, Regulation
from app.models.common import utcnow
from app.services.seed import seed_if_empty

router = APIRouter(prefix="/api", tags=["demo"])


def _ensure_demo_mode() -> None:
    """Вернуть 404, если демо-режим выключен (маршрута как бы нет)."""
    if not get_settings().demo_mode:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo mode is disabled",
        )


@router.post("/demo/reset")
def demo_reset(
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> dict[str, str]:
    """Очистить измерения, задачи и историю ТО, затем пересеять синтетику."""
    _ensure_demo_mode()
    db.execute(delete(Measurement))
    db.execute(delete(MaintenanceTask))
    db.execute(delete(MaintenanceHistory))
    db.commit()
    seed_if_empty(db)
    return {"status": "ok"}


@router.post("/demo/accident")
def demo_accident(
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> dict[str, str]:
    """Записать crit-измерение давления по первому насосу."""
    _ensure_demo_mode()
    equipment = db.scalar(select(Equipment).order_by(Equipment.id).limit(1))
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No equipment")

    regulation = db.scalar(
        select(Regulation).where(
            Regulation.equipment_type == equipment.type,
            Regulation.parameter == "pressure",
        )
    )
    value = regulation.crit_max + 5.0 if regulation is not None else 55.0
    db.add(
        Measurement(
            equipment_id=equipment.id,
            parameter="pressure",
            value=value,
            measured_at=utcnow(),
        )
    )
    db.commit()
    return {"status": "ok"}
