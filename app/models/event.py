"""Модели журнала событий: события задач и смены статусов параметров."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.common import utcnow

# Activity коды событий (русские подписи только в UI)
ACTIVITY_CREATED = "created"
ACTIVITY_ASSIGNED = "assigned"
ACTIVITY_IN_PROGRESS = "in_progress"
ACTIVITY_DONE = "done"
ACTIVITY_CLOSED = "closed"
ACTIVITY_CANCELLED = "cancelled"
ACTIVITY_ESCALATED = "escalated_warn_to_crit"
ACTIVITY_AUTO_CLOSED = "auto_closed"

ALL_ACTIVITIES = (
    ACTIVITY_CREATED,
    ACTIVITY_ASSIGNED,
    ACTIVITY_IN_PROGRESS,
    ACTIVITY_DONE,
    ACTIVITY_CLOSED,
    ACTIVITY_CANCELLED,
    ACTIVITY_ESCALATED,
    ACTIVITY_AUTO_CLOSED,
)


class TaskEvent(Base):
    """Событие жизненного цикла задачи: case_id = task_id."""

    __tablename__ = "task_event"
    __table_args__ = (
        Index("ix_task_event_task_ts", "task_id", "ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("maintenance_task.id", ondelete="CASCADE"),
        nullable=False,
    )
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        nullable=False,
    )
    activity: Mapped[str] = mapped_column(String(40), nullable=False)
    actor: Mapped[str] = mapped_column(String(50), default="system", nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"TaskEvent(id={self.id}, task_id={self.task_id}, "
            f"activity={self.activity!r}, ts={self.ts})"
        )


class StatusEvent(Base):
    """Событие смены статуса параметра оборудования (ok / warn / crit)."""

    __tablename__ = "status_event"
    __table_args__ = (
        Index("ix_status_event_eq_param_ts", "equipment_id", "parameter", "ts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("equipment.id", ondelete="CASCADE"),
        nullable=False,
    )
    parameter: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        nullable=False,
    )
    actor: Mapped[str] = mapped_column(String(50), default="system", nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"StatusEvent(id={self.id}, equipment_id={self.equipment_id}, "
            f"parameter={self.parameter!r}, status={self.status!r}, ts={self.ts})"
        )
