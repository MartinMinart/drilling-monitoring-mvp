"""Роутер светофора дашборда."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Equipment
from app.schemas.equipment import EquipmentStatusOut

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/status", response_model=list[EquipmentStatusOut])
def dashboard_status(db: Session = Depends(get_db)) -> list[EquipmentStatusOut]:
    """Светофор оборудования; расчёт статусов добавит services/monitoring на Этапе 4."""
    equipment = db.scalars(select(Equipment).order_by(Equipment.id)).all()
    return [
        EquipmentStatusOut(id=item.id, model=item.model, status="unknown", critical_params=[])
        for item in equipment
    ]
