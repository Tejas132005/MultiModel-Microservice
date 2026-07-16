from functools import lru_cache

from rerank_service.config import Settings
from rerank_service.services.rerank_service import RerankService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

_rerank_service = None

def get_rerank_service() -> RerankService:
    global _rerank_service
    if _rerank_service is None:
        settings = get_settings()
        _rerank_service = RerankService(settings=settings)
    return _rerank_service
