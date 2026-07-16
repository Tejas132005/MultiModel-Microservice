from functools import lru_cache

from llm_service.config import Settings
from llm_service.services.llm_service import LLMService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

def get_llm_service() -> LLMService:
    settings = get_settings()
    return LLMService(settings=settings)
