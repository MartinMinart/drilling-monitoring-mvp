"""Модель «Измерение» с индексами по оборудованию и времени."""
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.common import utcnow

__all__ = ["Measurement", "utcnow"]


class Measurement(Base):
    """Одно показание датчика: параметр, значение, время."""

    __tablename__ = "measurement"
    __table_args__ = (
        Index("ix_measurement_eq_time", "equipment_id", "measured_at"),
        # Последнее значение по параметру и окно графика (P1 A-04)
        Index("ix_measurement_eq_param_time", "equipment_id", "parameter", "measured_at"),
        Index("ix_measurement_measured_at", "measured_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("equipment.id", ondelete="CASCADE"),
        nullable=False,
    )
    parameter: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        nullable=False,
    )

    equipment: Mapped["Equipment"] = relationship(back_populates="measurements")  # noqa: F821

    def __repr__(self) -> str:
        return (
            f"Measurement(id={self.id}, param={self.parameter!r}, "
            f"value={self.value}, at={self.measured_at})"
        )
