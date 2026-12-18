"""Схемы оборудования, паспорта и светофора."""
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class HistoryOut(BaseModel):
    """Одна запись истории ТО."""

    model_config = ConfigDict(from_attributes=True)

    date: date
    type: str
    comment: str | None = None


class PassportOut(BaseModel):
    """Цифровой паспорт с историей ТО."""

    model_config = ConfigDict(from_attributes=True)

    inventory_no: str
    pdf_manual_url: str | None = None
    history: list[HistoryOut] = Field(default_factory=list)


class EquipmentOut(BaseModel):
    """Карточка оборудования."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    model: str
    serial_no: str
    install_date: date
    type: str
    role: str | None = None
    rig_id: int
    site: str
    # Светофор: расчёт добавит services/monitoring на Этапе 4
    status: str = "unknown"


class EquipmentStatusOut(BaseModel):
    """Строка светофора: статус оборудования и критичные параметры."""

    id: int
    model: str
    status: str
    critical_params: list[str] = Field(default_factory=list)
