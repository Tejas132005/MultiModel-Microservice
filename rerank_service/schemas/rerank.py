from pydantic import BaseModel
from typing import Optional, List, Dict

class ChunkInput(BaseModel):
    chunk_id: str
    content: str
    score: float
    metadata: Dict

class RerankRequest(BaseModel):
    query: str
    chunks: List[ChunkInput]
    top_k: int = 5

class RankedChunk(BaseModel):
    chunk_id: str
    content: str
    original_score: float
    rerank_score: float
    metadata: Dict

class RerankResponse(BaseModel):
    query: str
    ranked_chunks: List[RankedChunk]
    rerank_time_seconds: float
