"""Роутер оборудования: список, карточка, паспорт, измерения."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models import DigitalPassport, Equipment, MaintenanceHistory, Measurement
from app.models.common import as_utc
from app.schemas.equipment import EquipmentOut, HistoryOut, PassportOut
from app.schemas.measurement import MeasurementOut
from app.services.monitoring import equipment_status, equipment_statuses

router = APIRouter(prefix="/api", tags=["equipment"])


def _to_out(item: Equipment, status_value: str) -> EquipmentOut:
    """ORM → схема с уже рассчитанным статусом светофора."""
    return EquipmentOut(
        id=item.id,
        model=item.model,
        serial_no=item.serial_no,
        install_date=item.install_date,
        type=item.type,
        role=item.role,
        rig_id=item.rig_id,
        site=item.site,
        status=status_value,
    )


@router.get("/equipment", response_model=list[EquipmentOut])
def list_equipment(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[EquipmentOut]:
    """Список оборудования с пагинацией limit/offset."""
    equipment = list(
        db.scalars(
            select(Equipment).order_by(Equipment.id).offset(offset).limit(limit)
        ).all()
    )
    statuses = equipment_statuses(db, equipment)
    return [_to_out(item, statuses[item.id][0]) for item in equipment]


@router.get("/equipment/{equipment_id}", response_model=EquipmentOut)
def get_equipment(equipment_id: int, db: Session = Depends(get_db)) -> EquipmentOut:
    """Карточка оборудования; 404, если нет."""
    equipment = db.get(Equipment, equipment_id)
    if equipment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")
    status_value, _critical_params = equipment_status(db, equipment)
    return _to_out(equipment, status_value)


@router.get("/equipment/{equipment_id}/passport", response_model=PassportOut)
def get_passport(equipment_id: int, db: Session = Depends(get_db)) -> PassportOut:
    """Цифровой паспорт с историей ТО; 404, если паспорта нет."""
    passport = db.scalar(
        select(DigitalPassport).where(DigitalPassport.equipment_id == equipment_id)
    )
    if passport is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Passport not found")

    history = db.scalars(
        select(MaintenanceHistory)
        .where(MaintenanceHistory.equipment_id == equipment_id)
        .order_by(MaintenanceHistory.date)
    ).all()
    return PassportOut(
        inventory_no=passport.inventory_no,
        pdf_manual_url=passport.pdf_manual_url,
        history=[HistoryOut.model_validate(item) for item in history],
    )


@router.get("/equipment/{equipment_id}/measurements", response_model=list[MeasurementOut])
def list_measurements(
    equipment_id: int,
    start: datetime | None = Query(default=None, alias="from"),
    end: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=60, ge=1, le=1500),
    db: Session = Depends(get_db),
) -> list[Measurement]:
    """Измерения за период (UTC), сортировка по measured_at, limit <= 1500."""
    if db.get(Equipment, equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")

    if start is not None and end is not None and as_utc(start) > as_utc(end):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="'from' must not be greater than 'to'",
        )

    query = select(Measurement).where(Measurement.equipment_id == equipment_id)
    if start is not None:
        query = query.where(Measurement.measured_at >= as_utc(start))
    if end is not None:
        query = query.where(Measurement.measured_at <= as_utc(end))
    query = query.order_by(Measurement.measured_at.asc(), Measurement.id.asc()).limit(limit)
    return list(db.scalars(query))
