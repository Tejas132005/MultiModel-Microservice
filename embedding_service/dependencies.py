from functools import lru_cache

from embedding_service.config import Settings
from embedding_service.services.embedding_service import EmbeddingService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

# Singleton instance of EmbeddingService to ensure model is loaded only once
_embedding_service = None

def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        settings = get_settings()
        _embedding_service = EmbeddingService(settings=settings)
    return _embedding_service
