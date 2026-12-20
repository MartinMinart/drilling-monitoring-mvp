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

# Расшифровки для title бейджей (доступность и подсказки)
STATUS_TITLES = {
    "ok": "значение в пределах нормы",
    "warn": "значение за предупредительным порогом",
    "crit": "значение за критическим порогом",
    "unknown": "нет свежих данных (имитация обрыва связи)",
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

TYPE_LABELS = {
    "mud_pump": "Буровой насос",
    "charge_pump": "Питающий насос",
    "aux_pump": "Вспомогательный",
}

ROLE_LABELS = {
    "main": "Основной",
    "charge": "Питающий",
    "aux": "Вспомогательный",
}

PARAMETER_LABELS = {
    "pressure_discharge": "Давление нагнетания",
    "pressure_inlet": "Давление на входе",
    "temperature_mud": "Температура раствора",
    "temperature_bearing": "Температура подшипников",
    "temperature_reducer": "Температура редуктора",
    "vibration": "Вибрация",
    "stroke_rate": "Частота ходов",
    "compensator_pressure": "Пневмокомпенсатор",
    "lube_pressure": "Давление смазки",
    "level_doliv": "Уровень долива",
    "current_motor": "Ток привода",
    "power_kw": "Мощность",
    "motor_hours": "Моточасы",
}

ACTIVITY_LABELS = {
    "created": "Создана",
    "assigned": "Назначена",
    "in_progress": "В работе",
    "done": "Выполнена",
    "closed": "Закрыта",
    "cancelled": "Отменена",
    "escalated_warn_to_crit": "Эскалация",
    "auto_closed": "Автозакрыта",
}

# Канонический порядок параметров в UI (как в SPEC 3.2)
PARAMETER_ORDER = (
    "pressure_discharge",
    "pressure_inlet",
    "temperature_mud",
    "temperature_bearing",
    "temperature_reducer",
    "vibration",
    "stroke_rate",
    "compensator_pressure",
    "lube_pressure",
    "level_doliv",
    "current_motor",
    "power_kw",
    "motor_hours",
)


def status_label(value: str) -> str:
    """Русская подпись статуса светофора."""
    return STATUS_LABELS.get(value, value)


def status_badge_class(value: str) -> str:
    """CSS-класс бейджа статуса (badge-ok/badge-warn/badge-crit/badge-unknown)."""
    return STATUS_BADGE_CLASSES.get(value, "badge-unknown")


def status_title(value: str) -> str:
    """Расшифровка статуса для атрибута title бейджа."""
    return STATUS_TITLES.get(value, value)


def task_status_label(value: str) -> str:
    """Русская подпись статуса задачи."""
    return TASK_STATUS_LABELS.get(value, value)


def priority_label(value: str) -> str:
    """Русская подпись приоритета задачи."""
    return PRIORITY_LABELS.get(value, value)


def type_label(value: str) -> str:
    """Русское название типа оборудования."""
    return TYPE_LABELS.get(value, value)


def role_label(value: str | None) -> str:
    """Русское название роли оборудования в насосном блоке."""
    if not value:
        return "—"
    return ROLE_LABELS.get(value, value)


def parameter_label(value: str) -> str:
    """Русское название параметра."""
    return PARAMETER_LABELS.get(value, value)


def activity_label(value: str) -> str:
    """Русская подпись события process mining."""
    return ACTIVITY_LABELS.get(value, value)
