"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized configuration for The Research Desk."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "The Research Desk API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    demo_mode: bool = True
    log_level: str = "INFO"

    # LLM Provider
    llm_provider: str = "mock"
    gemini_api_key: str = ""
    openrouter_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2

    # Database
    database_url: str = "sqlite:///./research_desk.db"

    # Feature Flags
    enable_peer_comparison: bool = False
    enable_pdf_export: bool = False
    enable_watchlist: bool = False
    enable_risk_alerts: bool = False
    enable_fundamental_agent: bool = True
    enable_macro_agent: bool = True
    enable_ml_model: bool = True

    # ML Configuration
    ml_target_horizon_days: int = 5
    ml_pos_threshold: float = 0.015
    ml_neg_threshold: float = -0.015
    ml_model_dir: str = "./models"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
