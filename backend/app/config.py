from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    app_name: str = "AI4Docs"
    debug: bool = True
    max_upload_size: int = 100 * 1024 * 1024  # 100MB

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ai4docs"

    # Redis
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"

    # Crawl4AI
    crawl4ai_url: str = "http://localhost:11235"

    # Storage
    storage_path: str = "./storage"

    # LLM Defaults
    default_high_llm_url: str = "http://localhost:8080/v1"
    default_high_llm_model: str = "gemma4:31b-cloud"
    default_high_llm_key: str = ""

    default_medium_llm_url: str = "http://localhost:8080/v1"
    default_medium_llm_model: str = "gemma4:e4b"
    default_medium_llm_key: str = ""

    default_low_llm_url: str = "http://localhost:8080/v1"
    default_low_llm_model: str = "gemma3:4b-cloud"
    default_low_llm_key: str = ""

    # OCR
    ocr_primary: str = "rapidocr"
    ocr_fallback: str = "easyocr"
    ocr_confidence_threshold: float = 0.7

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
