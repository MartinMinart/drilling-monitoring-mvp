"""Application configuration loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# Заглушка ключа API: недопустима в production (fail-fast в lifespan)
DEFAULT_API_KEY = "change-me-in-render"


class Settings(BaseSettings):
    """Настройки приложения (читаются из .env и окружения)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Drilling Monitoring MVP"
    app_env: str = "development"
    log_level: str = "INFO"
    demo_mode: bool = True

    database_url: str = "sqlite:///./data/demo.db"

    # Мониторинг (SPEC 2, 3.3, 3.4)
    retention_hours: int = 72
    # В DEMO_MODE храним 30 дней истории (почасовой график, ADR-021)
    demo_retention_hours: int = 720
    stale_seconds: int = 60
    # В DEMO_MODE данные имитируют обрывы VSAT: порог устаревания шире (ADR-013)
    demo_stale_seconds: int = 300
    auto_close_k: int = 3

    # Фоновые задачи и аналитика (вынесено из констант)
    # Статусы меняются раз в 2 минуты (или вручную кнопкой «Следующий шаг»)
    simulator_interval_seconds: float = 120
    simulator_seed: int = 42
    simulator_outage_every_n_steps: int = 10
    simulator_outage_duration_steps: int = 3
    retention_interval_seconds: int = 600
    motor_hours_every_n_steps: int = 5
    open_overdue_minutes: int = 60

    api_key: str = DEFAULT_API_KEY

    @property
    def stale_limit_seconds(self) -> int:
        """Эффективный порог устаревания измерений для светофора."""
        return self.demo_stale_seconds if self.demo_mode else self.stale_seconds

    @property
    def effective_retention_hours(self) -> int:
        """Эффективный retention: в демо 30 дней, в проде — RETENTION_HOURS."""
        return self.demo_retention_hours if self.demo_mode else self.retention_hours


@lru_cache
def get_settings() -> Settings:
    """Вернуть кэшированный объект настроек."""
    return Settings()
