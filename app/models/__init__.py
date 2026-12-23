"""Экспорт всех ORM-моделей."""
from app.models.equipment import DigitalPassport, Equipment
from app.models.event import StatusEvent, TaskEvent
from app.models.history import MaintenanceHistory
from app.models.measurement import Measurement
from app.models.regulation import Regulation
from app.models.rig import Rig
from app.models.task import MaintenanceTask

__all__ = [
    "Rig",
    "Equipment",
    "DigitalPassport",
    "MaintenanceHistory",
    "Measurement",
    "Regulation",
    "MaintenanceTask",
    "TaskEvent",
    "StatusEvent",
]
