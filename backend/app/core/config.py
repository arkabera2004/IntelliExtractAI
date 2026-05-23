import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration settings."""

    # API Configuration
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "IntelliExtract AI"
    PROJECT_DESCRIPTION: str = "AI-powered document extraction platform"
    VERSION: str = "1.0.0"

    # Server
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8000
    DEBUG: bool = False
    RELOAD: bool = False
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str = "sqlite:///./extractions.db"
    SQLALCHEMY_ECHO: bool = False

    # AI/LLM Configuration
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GEMINI_TEMPERATURE: float = 0.3
    DEMO_MODE: bool = False  # Set to True to use mock extraction without API key

    # Groq backup (optional)
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "mixtral-8x7b-32768"

    # File Upload
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: list = ["pdf", "txt", "png", "jpg", "jpeg"]
    UPLOAD_DIR: str = "uploads"

    # OCR Configuration
    ENABLE_OCR: bool = True
    OCR_LANGUAGE: str = "eng"

    # Extraction Configuration
    EXTRACTION_TIMEOUT: int = 120
    CONFIDENCE_THRESHOLD: float = 0.3

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def get_cors_origins(self) -> list:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


def get_settings() -> Settings:
    """Get settings instance - reloads from .env each time for development."""
    return Settings()


def get_upload_dir() -> Path:
    """Get upload directory path, creating if necessary."""
    settings = get_settings()
    upload_path = Path(settings.UPLOAD_DIR)
    upload_path.mkdir(exist_ok=True)
    return upload_path
