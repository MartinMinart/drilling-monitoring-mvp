"""Модель «Задача на обслуживание» (жизненный цикл из State-диаграммы)."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.common import utcnow

# Статусы — коды (русские подписи только в UI, см. SPEC 3.1)
STATUS_CREATED = "created"
STATUS_ASSIGNED = "assigned"
STATUS_IN_PROGRESS = "in_progress"
STATUS_DONE = "done"
STATUS_CLOSED = "closed"
STATUS_CANCELLED = "cancelled"

ALL_STATUSES = (
    STATUS_CREATED,
    STATUS_ASSIGNED,
    STATUS_IN_PROGRESS,
    STATUS_DONE,
    STATUS_CLOSED,
    STATUS_CANCELLED,
)

# Открытые задачи участвуют в дедупликации (SPEC 3.4)
OPEN_TASK_STATUSES = (STATUS_CREATED, STATUS_ASSIGNED, STATUS_IN_PROGRESS, STATUS_DONE)

# Приоритеты
PRIORITY_PLANNED = "planned"
PRIORITY_URGENT = "urgent"

ALL_PRIORITIES = (PRIORITY_PLANNED, PRIORITY_URGENT)

# Причины закрытия
CLOSED_REASON_AUTO_OK = "auto_ok"
CLOSED_REASON_MANUAL = "manual"
CLOSED_REASON_CANCELLED = "cancelled"
CLOSED_REASON_STALE_RESTART = "stale_restart"


class MaintenanceTask(Base):
    """Работа, которую надо выполнить по оборудованию."""

    __tablename__ = "maintenance_task"
    __table_args__ = (
        # Ускоряет поиск открытой задачи при дедупликации
        Index("ix_task_eq_param_status", "equipment_id", "parameter", "status"),
        # Одна открытая задача на пару (equipment_id, parameter) на уровне БД
        Index(
            "ux_task_open_eq_param",
            "equipment_id",
            "parameter",
            unique=True,
            sqlite_where=text(
                "status IN ('created', 'assigned', 'in_progress', 'done')"
            ),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("equipment.id", ondelete="CASCADE"),
        nullable=False,
    )
    parameter: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column(String(200), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default=PRIORITY_PLANNED, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default=STATUS_CREATED, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    closed_reason: Mapped[str | None] = mapped_column(String(30), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        nullable=False,
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    equipment: Mapped["Equipment"] = relationship(back_populates="tasks")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"MaintenanceTask(id={self.id}, param={self.parameter!r}, "
            f"type={self.type!r}, status={self.status!r}, priority={self.priority!r})"
        )
