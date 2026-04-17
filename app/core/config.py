from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:latest"
    ollama_timeout: int = 60
    ollama_max_retries: int = 3

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/finpilot.db"

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    secret_key: str = "change-me-in-production"

    # RAG
    chroma_persist_dir: str = "./data/chroma"
    embedding_model: str = "all-MiniLM-L6-v2"

    # OCR
    ocr_enabled: bool = True
    ocr_languages: str = "en"

    # Forecasting
    forecast_horizon_months: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
