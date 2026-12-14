"""Роутер измерений: приём показаний датчиков."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.api.utils import as_utc
from app.models import Equipment, Measurement
from app.models.common import utcnow
from app.schemas.measurement import MeasurementCreate, MeasurementOut

router = APIRouter(prefix="/api", tags=["measurements"])


@router.post("/measurements", response_model=MeasurementOut, status_code=status.HTTP_201_CREATED)
def create_measurement(
    payload: MeasurementCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> MeasurementOut:
    """Принять измерение. Побочные эффекты monitoring — Этап 4."""
    if db.get(Equipment, payload.equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")

    measured_at = as_utc(payload.measured_at) if payload.measured_at is not None else utcnow()
    if measured_at > utcnow():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="measured_at must not be in the future",
        )

    measurement = Measurement(
        equipment_id=payload.equipment_id,
        parameter=payload.parameter,
        value=payload.value,
        measured_at=measured_at,
    )
    db.add(measurement)
    db.commit()
    db.refresh(measurement)

    return MeasurementOut(
        id=measurement.id,
        equipment_id=measurement.equipment_id,
        parameter=measurement.parameter,
        value=measurement.value,
        measured_at=measurement.measured_at,
        status=None,
    )
