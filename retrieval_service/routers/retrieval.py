from fastapi import APIRouter, Depends
from retrieval_service.schemas.retrieval import RetrievalRequest, RetrievalResponse
from retrieval_service.services.retrieval_service import RetrievalService
from retrieval_service.dependencies import get_retrieval_service

router = APIRouter(prefix="/retrieval", tags=["Retrieval"])

@router.post("/retrieve", response_model=RetrievalResponse)
async def retrieve(
    request: RetrievalRequest,
    service: RetrievalService = Depends(get_retrieval_service)
):
    return await service.retrieve(request)
