import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    CHROMA_PATH: str = "./chroma_db"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHUNK_SIZE: int = 900
    CHUNK_OVERLAP: int = 150
    DOCUMENT_SERVICE_URL: str = "http://localhost:8001"
    EMBEDDING_SERVICE_PORT: int = 8002

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'),
        extra='ignore'
    )
