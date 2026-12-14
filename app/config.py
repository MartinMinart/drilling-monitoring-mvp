"""Application configuration loaded from environment variables."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения (читаются из .env и окружения)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Drilling Monitoring MVP"
    app_env: str = "development"
    demo_mode: bool = True

    database_url: str = "sqlite:///./data/demo.db"

    # Мониторинг (SPEC 2, 3.3, 3.4)
    retention_hours: int = 72
    stale_seconds: int = 60
    # В DEMO_MODE данные имитируют обрывы VSAT: порог устаревания шире (ADR-013)
    demo_stale_seconds: int = 300
    auto_close_k: int = 3

    api_key: str = "change-me-in-render"
    secret_key: str = "change-me-too"

    @property
    def stale_limit_seconds(self) -> int:
        """Эффективный порог устаревания измерений для светофора."""
        return self.demo_stale_seconds if self.demo_mode else self.stale_seconds


@lru_cache
def get_settings() -> Settings:
    """Вернуть кэшированный объект настроек."""
    return Settings()
