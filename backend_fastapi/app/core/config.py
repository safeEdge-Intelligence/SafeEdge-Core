from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration, sourced from environment / .env (12-factor)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://localhost:5432/safeedge"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    default_page_size: int = 100
    max_page_size: int = 1000

    # CRITICAL AI-prediction email alerts (see app/core/email_alert.py).
    # smtp_username/smtp_password empty = alerting is disabled; no crash,
    # just skipped, so a fresh clone without these set still runs fine.
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    alert_email_to: str = ""

    @property
    def email_alerts_enabled(self) -> bool:
        return bool(self.smtp_username and self.smtp_password and self.alert_email_to)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
