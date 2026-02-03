from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/api_scheduler"
    
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = True
    
    # Scheduling
    APSCHEDULER_TIMEZONE: str = "UTC"
    MAX_CONCURRENT_REQUESTS: int = 100
    
    # HTTP Request defaults
    REQUEST_TIMEOUT_SECONDS: int = 30
    REQUEST_MAX_RETRIES: int = 3
    
    # Observability
    LOG_LEVEL: str = "INFO"
    ENABLE_METRICS: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
