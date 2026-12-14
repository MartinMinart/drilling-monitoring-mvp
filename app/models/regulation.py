"""Модель «Регламент»: 4 порога + единица измерения."""
from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Regulation(Base):
    """Правило из руководства: параметр -> пороги -> действие.

    Пороги min nullable: для счётчиков (motor_hours) есть только верхняя граница.
    """

    __tablename__ = "regulation"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_type: Mapped[str] = mapped_column(String(50), nullable=False)
    parameter: Mapped[str] = mapped_column(String(50), nullable=False)  # pressure, temperature...
    unit: Mapped[str] = mapped_column(String(20), nullable=False)      # бар, °C, мм/с, ч

    warn_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    warn_max: Mapped[float] = mapped_column(Float, nullable=False)
    crit_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    crit_max: Mapped[float] = mapped_column(Float, nullable=False)

    action: Mapped[str] = mapped_column(Text, nullable=False)
    interval_hours: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        return (
            f"Regulation(id={self.id}, type={self.equipment_type!r}, "
            f"param={self.parameter!r}, warn=[{self.warn_min};{self.warn_max}], "
            f"crit=[{self.crit_min};{self.crit_max}])"
        )
