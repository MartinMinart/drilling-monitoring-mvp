"""Роутер измерений: приём показаний датчиков."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.models import Equipment, Measurement
from app.models.common import as_utc, utcnow
from app.schemas.measurement import MeasurementCreate, MeasurementOut
from app.services.monitoring import check_regulations, classify_status, find_regulation

router = APIRouter(prefix="/api", tags=["measurements"])


@router.post("/measurements", response_model=MeasurementOut, status_code=status.HTTP_201_CREATED)
def create_measurement(
    payload: MeasurementCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> MeasurementOut:
    """Принять измерение: сохранить и прогнать правила мониторинга."""
    equipment = db.get(Equipment, payload.equipment_id)
    if equipment is None:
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
    db.flush()

    regulation = find_regulation(db, equipment.type, measurement.parameter)
    status_value = (
        classify_status(measurement.value, regulation) if regulation is not None else "unknown"
    )
    check_regulations(db, measurement, equipment)

    db.commit()
    db.refresh(measurement)

    return MeasurementOut(
        id=measurement.id,
        equipment_id=measurement.equipment_id,
        parameter=measurement.parameter,
        value=measurement.value,
        measured_at=measurement.measured_at,
        status=status_value,
    )
