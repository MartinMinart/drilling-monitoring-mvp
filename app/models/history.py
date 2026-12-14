"""Модель «История ТО» (записи в цифровом паспорте)."""
import datetime as dt

from sqlalchemy import Date, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MaintenanceHistory(Base):
    """Одна запись истории технического обслуживания оборудования."""

    __tablename__ = "maintenance_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("equipment.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Аннотация через dt.date, чтобы имя поля не перекрывало тип при вычислении
    date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    type: Mapped[str] = mapped_column(String(200), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    equipment: Mapped["Equipment"] = relationship(back_populates="history")  # noqa: F821

    def __repr__(self) -> str:
        return f"MaintenanceHistory(id={self.id}, date={self.date}, type={self.type!r})"
