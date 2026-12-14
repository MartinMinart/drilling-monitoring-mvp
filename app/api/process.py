"""Роутер process mining: сводка и экспорт event log (Этап 8)."""
import csv
import io

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.process import ProcessSummaryOut
from app.services.process_analytics import (
    CSV_COLUMNS,
    event_log_rows,
    get_process_summary,
)

router = APIRouter(prefix="/api/process", tags=["process"])


@router.get("/summary", response_model=ProcessSummaryOut)
def process_summary(db: Session = Depends(get_db)) -> ProcessSummaryOut:
    """Сводка process mining: MTTR, автозакрытия, эскалации, переходы."""
    return ProcessSummaryOut(**get_process_summary(db))


@router.get("/export.csv")
def export_csv(db: Session = Depends(get_db)) -> Response:
    """Выгрузить event log задач в CSV (case_id, activity, timestamp, ...)."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for row in event_log_rows(db):
        writer.writerow([row[column] for column in CSV_COLUMNS])
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="task_events.csv"'},
    )
