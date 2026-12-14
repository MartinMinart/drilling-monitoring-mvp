"""Роутер измерений: приём показаний датчиков."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_api_key
from app.models import Equipment, Measurement
from app.models.common import as_utc, utcnow
from app.schemas.measurement import MeasurementCreate, MeasurementOut
from app.services.monitoring import check_regulations, classify_status, find_regulation
from app.services.resilience import run_with_lock_retry

router = APIRouter(prefix="/api", tags=["measurements"])


def _persist_measurement(
    db: Session,
    payload: MeasurementCreate,
    measured_at: datetime,
) -> tuple[Measurement, str]:
    """Записать измерение, прогнать мониторинг и закоммитить."""
    equipment = db.get(Equipment, payload.equipment_id)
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
    return measurement, status_value


@router.post("/measurements", response_model=MeasurementOut, status_code=status.HTTP_201_CREATED)
def create_measurement(
    payload: MeasurementCreate,
    db: Session = Depends(get_db),
    _: None = Depends(require_api_key),
) -> MeasurementOut:
    """Принять измерение: сохранить и прогнать правила мониторинга."""
    if db.get(Equipment, payload.equipment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Equipment not found")

    measured_at = as_utc(payload.measured_at) if payload.measured_at is not None else utcnow()
    if measured_at > utcnow():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="measured_at must not be in the future",
        )

    try:
        measurement, status_value = run_with_lock_retry(
            lambda: _persist_measurement(db, payload, measured_at),
            description="POST /api/measurements",
            on_retry=db.rollback,
        )
    except OperationalError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is busy, retry later",
        ) from error

    return MeasurementOut(
        id=measurement.id,
        equipment_id=measurement.equipment_id,
        parameter=measurement.parameter,
        value=measurement.value,
        measured_at=measurement.measured_at,
        status=status_value,
    )
