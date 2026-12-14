"""Русские подписи и CSS-классы для UI (в API остаются коды)."""

STATUS_LABELS = {
    "ok": "Норма",
    "warn": "Предупреждение",
    "crit": "Критично",
    "unknown": "Нет данных",
}

STATUS_BADGE_CLASSES = {
    "ok": "badge-ok",
    "warn": "badge-warn",
    "crit": "badge-crit",
    "unknown": "badge-unknown",
}

TASK_STATUS_LABELS = {
    "created": "Создана",
    "assigned": "Назначена",
    "in_progress": "В работе",
    "done": "Выполнена",
    "closed": "Закрыта",
    "cancelled": "Отменена",
}

PRIORITY_LABELS = {
    "planned": "Плановая",
    "urgent": "Срочная",
}

PARAMETER_LABELS = {
    "pressure": "Давление",
    "temperature": "Температура",
    "vibration": "Вибрация",
    "motor_hours": "Моточасы",
}

# Канонический порядок параметров в UI (как в SPEC 3.2)
PARAMETER_ORDER = ("pressure", "temperature", "vibration", "motor_hours")


def status_label(value: str) -> str:
    """Русская подпись статуса светофора."""
    return STATUS_LABELS.get(value, value)


def status_badge_class(value: str) -> str:
    """CSS-класс бейджа статуса (badge-ok/badge-warn/badge-crit/badge-unknown)."""
    return STATUS_BADGE_CLASSES.get(value, "badge-unknown")


def task_status_label(value: str) -> str:
    """Русская подпись статуса задачи."""
    return TASK_STATUS_LABELS.get(value, value)


def priority_label(value: str) -> str:
    """Русская подпись приоритета задачи."""
    return PRIORITY_LABELS.get(value, value)


def parameter_label(value: str) -> str:
    """Русское название параметра."""
    return PARAMETER_LABELS.get(value, value)
