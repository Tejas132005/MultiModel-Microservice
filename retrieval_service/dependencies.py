from functools import lru_cache

from retrieval_service.config import Settings
from retrieval_service.services.retrieval_service import RetrievalService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

_retrieval_service = None

def get_retrieval_service() -> RetrievalService:
    global _retrieval_service
    if _retrieval_service is None:
        settings = get_settings()
        _retrieval_service = RetrievalService(settings=settings)
    return _retrieval_service
