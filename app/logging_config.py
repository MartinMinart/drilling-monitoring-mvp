"""Настройка логирования через dictConfig (уровень из LOG_LEVEL, вывод в stdout)."""
import copy
import logging.config

from app.config import get_settings

LOGGING_CONFIG: dict = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        }
    },
    "handlers": {
        "stdout": {
            "class": "logging.StreamHandler",
            "formatter": "default",
            "stream": "ext://sys.stdout",
        }
    },
    "root": {
        "handlers": ["stdout"],
        "level": "INFO",
    },
}


def configure_logging(level: str | None = None) -> None:
    """Применить dictConfig; уровень берётся из аргумента или LOG_LEVEL."""
    config = copy.deepcopy(LOGGING_CONFIG)
    config["root"]["level"] = (level or get_settings().log_level).upper()
    logging.config.dictConfig(config)
