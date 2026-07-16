from pydantic import BaseModel
from typing import Optional, List, Dict

class ContextChunk(BaseModel):
    chunk_id: str
    content: str
    metadata: Dict

class GenerateRequest(BaseModel):
    query: str
    context_chunks: List[ContextChunk]
    model_name: Optional[str] = None

class GenerateResponse(BaseModel):
    query: str
    answer: str
    model_used: str
    generation_time_seconds: float
    context_chunks_used: int

class ModelInfo(BaseModel):
    name: str
    provider: str
    status: str

class ModelListResponse(BaseModel):
    models: List[ModelInfo]

class LoadModelRequest(BaseModel):
    model_name: str

class LoadModelResponse(BaseModel):
    message: str
    model_name: str

class UnloadModelResponse(BaseModel):
    message: str
