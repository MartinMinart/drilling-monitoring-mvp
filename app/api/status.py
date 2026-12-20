"""Роутер светофора дашборда."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import Equipment
from app.schemas.equipment import EquipmentStatusOut
from app.services.monitoring import STATUS_RANK, equipment_statuses

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/status", response_model=list[EquipmentStatusOut])
def dashboard_status(db: Session = Depends(get_db)) -> list[EquipmentStatusOut]:
    """Светофор оборудования, сначала критичные (сортировка crit→warn→unknown→ok)."""
    equipments = list(db.scalars(select(Equipment)).all())
    statuses = equipment_statuses(db, equipments)
    rows: list[EquipmentStatusOut] = []
    for equipment in equipments:
        status_value, critical_params = statuses[equipment.id]
        rows.append(
            EquipmentStatusOut(
                id=equipment.id,
                model=equipment.model,
                status=status_value,
                critical_params=critical_params,
            )
        )
    rows.sort(key=lambda item: (STATUS_RANK.get(item.status, len(STATUS_RANK)), item.id))
    return rows
