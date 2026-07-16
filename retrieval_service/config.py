import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    CHROMA_PATH: str = "./chroma_db"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    TOP_K: int = 5
    RETRIEVAL_SERVICE_PORT: int = 8003

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'),
        extra='ignore'
    )
