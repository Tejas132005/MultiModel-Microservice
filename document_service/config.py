"""Document Service configuration."""
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from shared_paths import DATABASE_URL, UPLOAD_DIR


class Settings(BaseSettings):
    """Document service settings loaded from .env."""
    DATABASE_URL: str = DATABASE_URL
    UPLOAD_DIR: str = UPLOAD_DIR
    DOCUMENT_SERVICE_PORT: int = 8001

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'),
        extra='ignore'
    )
