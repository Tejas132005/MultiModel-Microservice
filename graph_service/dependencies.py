from functools import lru_cache

from graph_service.config import Settings
from graph_service.services.graph_service import GraphService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

def get_graph_service() -> GraphService:
    settings = get_settings()
    return GraphService(settings=settings)
