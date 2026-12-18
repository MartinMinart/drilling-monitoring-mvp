"""Модели «Оборудование» и «Цифровой паспорт» (связь 1:1)."""
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Equipment(Base):
    """Конкретный экземпляр оборудования на буровой (например, насос)."""

    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    serial_no: Mapped[str] = mapped_column(String(100), nullable=False)
    install_date: Mapped[date] = mapped_column(Date, nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    # mud_pump, charge_pump, aux_pump, top_drive...
    role: Mapped[str | None] = mapped_column(String(50), nullable=True)  # main, charge, aux
    rig_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("rig.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Дублирует название площадки для отчётности (см. SPEC 3.1)
    site: Mapped[str] = mapped_column(String(200), nullable=False)

    # Связи
    rig: Mapped["Rig"] = relationship(back_populates="equipment")  # noqa: F821
    passport: Mapped["DigitalPassport"] = relationship(
        back_populates="equipment",
        uselist=False,
        cascade="all, delete-orphan",
    )
    measurements: Mapped[list["Measurement"]] = relationship(  # noqa: F821
        back_populates="equipment",
        cascade="all, delete-orphan",
    )
    tasks: Mapped[list["MaintenanceTask"]] = relationship(  # noqa: F821
        back_populates="equipment",
        cascade="all, delete-orphan",
    )
    history: Mapped[list["MaintenanceHistory"]] = relationship(  # noqa: F821
        back_populates="equipment",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"Equipment(id={self.id}, model={self.model!r}, type={self.type!r})"


class DigitalPassport(Base):
    """Цифровой паспорт оборудования (один к одному с Equipment)."""

    __tablename__ = "passport"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    equipment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("equipment.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    inventory_no: Mapped[str] = mapped_column(String(100), nullable=False)
    pdf_manual_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    equipment: Mapped["Equipment"] = relationship(back_populates="passport")

    def __repr__(self) -> str:
        return f"DigitalPassport(id={self.id}, inventory_no={self.inventory_no!r})"
