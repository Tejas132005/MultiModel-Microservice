from fastapi import APIRouter, Depends
from llm_service.schemas.llm import (
    GenerateRequest, GenerateResponse, ModelListResponse,
    LoadModelRequest, LoadModelResponse, UnloadModelResponse
)
from llm_service.services.llm_service import LLMService
from llm_service.dependencies import get_llm_service

router = APIRouter(prefix="/llm", tags=["LLM"])

@router.post("/generate", response_model=GenerateResponse)
async def generate(
    request: GenerateRequest,
    service: LLMService = Depends(get_llm_service)
):
    return await service.generate(request)

@router.get("/models", response_model=ModelListResponse)
async def list_models(
    service: LLMService = Depends(get_llm_service)
):
    return await service.list_models()

@router.post("/load", response_model=LoadModelResponse)
async def load_model(
    request: LoadModelRequest,
    service: LLMService = Depends(get_llm_service)
):
    return await service.load_model(request.model_name)

@router.post("/unload", response_model=UnloadModelResponse)
async def unload_model(
    service: LLMService = Depends(get_llm_service)
):
    return await service.unload_model()
