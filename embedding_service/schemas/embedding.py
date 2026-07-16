from pydantic import BaseModel
from typing import Optional, List, Dict

class EmbedRequest(BaseModel):
    document_id: int
    file_path: str

class EmbedResponse(BaseModel):
    message: str
    document_id: int
    total_chunks: int
    collection_name: str
    processing_time_seconds: float

class RebuildRequest(BaseModel):
    document_id: int
    file_path: str
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None

class RebuildResponse(BaseModel):
    message: str
    document_id: int
    total_chunks: int
    processing_time_seconds: float

class CollectionInfo(BaseModel):
    name: str
    count: int
    metadata: Optional[Dict] = None

class CollectionListResponse(BaseModel):
    collections: List[CollectionInfo]

class EmbeddingStatusResponse(BaseModel):
    model_name: str
    model_loaded: bool
    chroma_path: str
    total_collections: int
    total_documents: int

class DeleteCollectionResponse(BaseModel):
    message: str
    collection_name: str
