from fastapi import APIRouter, Depends
from graph_service.schemas.chat import ChatRequest, ChatResponse
from graph_service.services.graph_service import GraphService
from graph_service.dependencies import get_graph_service

router = APIRouter(prefix="/graph", tags=["Graph"])

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    service: GraphService = Depends(get_graph_service)
):
    return await service.chat(request)
