from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import AsyncGenerator
from functools import lru_cache

from document_service.database import AsyncSessionLocal
from document_service.config import Settings
from document_service.services.document_service import DocumentService

@lru_cache()
def get_settings() -> Settings:
    return Settings()

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

def get_document_service(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings)
) -> DocumentService:
    return DocumentService(db=db, settings=settings)
