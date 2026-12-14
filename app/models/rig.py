"""Модель «Буровая установка»."""
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Rig(Base):
    """Буровая установка, на которой смонтировано оборудование."""

    __tablename__ = "rig"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)

    equipment: Mapped[list["Equipment"]] = relationship(  # noqa: F821
        back_populates="rig",
    )

    def __repr__(self) -> str:
        return f"Rig(id={self.id}, name={self.name!r})"
