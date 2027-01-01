"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """SMART AGRI configuration settings."""

    app_name: str = "SMART AGRI"
    app_env: str = "development"
    secret_key: str = "dev-only-insecure-key-replace-in-env"
    cors_origins: str = "*"

    # Database: defaults to local SQLite for zero-config dev; set DATABASE_URL for Supabase/PostgreSQL
    database_url: str = "sqlite:///./smart_agri.db"

    # Optional Supabase integration
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # Optional Weather API (OpenWeatherMap)
    weather_api_key: str = ""
    weather_lat: float = 17.3850
    weather_lon: float = 78.4867

    # Optional MQTT broker for real ESP32 hardware
    mqtt_broker_host: str = ""
    mqtt_broker_port: int = 1883
    mqtt_username: str = ""
    mqtt_password: str = ""
    mqtt_topic_prefix: str = "smart_agri"

    # Optional LLM keys
    openai_api_key: str = ""
    gemini_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
