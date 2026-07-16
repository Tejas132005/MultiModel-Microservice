from fastapi import APIRouter, Depends
from rerank_service.schemas.rerank import RerankRequest, RerankResponse
from rerank_service.services.rerank_service import RerankService
from rerank_service.dependencies import get_rerank_service

router = APIRouter(prefix="/rerank", tags=["Rerank"])

@router.post("", response_model=RerankResponse)
async def rerank(
    request: RerankRequest,
    service: RerankService = Depends(get_rerank_service)
):
    return await service.rerank(request)
