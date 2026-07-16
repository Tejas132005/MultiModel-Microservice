import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DOCUMENT_SERVICE_URL: str = "http://localhost:8001"
    EMBEDDING_SERVICE_URL: str = "http://localhost:8002"
    RETRIEVAL_SERVICE_URL: str = "http://localhost:8003"
    RERANK_SERVICE_URL: str = "http://localhost:8004"
    LLM_SERVICE_URL: str = "http://localhost:8005"
    TOP_K: int = 5
    GRAPH_SERVICE_PORT: int = 8006

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env'),
        extra='ignore'
    )
