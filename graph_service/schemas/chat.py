from pydantic import BaseModel
from typing import Optional, List, Dict


class ChatRequest(BaseModel):
    query: str
    document_id: Optional[int] = None
    file_path: Optional[str] = None
    top_k: int = 5
    model_name: Optional[str] = None


class ChatResponse(BaseModel):
    query: str
    answer: str
    sources: List[Dict]
    retrieval_time: float
    rerank_time: float
    generation_time: float
    total_time: float
    embed_time: float = 0.0
    total_chunks: int = 0
