from pydantic import BaseModel
from typing import Optional, List, Dict

class RetrievalRequest(BaseModel):
    query: str
    top_k: int = 5
    document_id: Optional[int] = None
    collection_name: str = "documents"

class RetrievedChunk(BaseModel):
    chunk_id: str
    content: str
    score: float
    metadata: Dict

class RetrievalResponse(BaseModel):
    query: str
    chunks: List[RetrievedChunk]
    total_retrieved: int
    retrieval_time_seconds: float
