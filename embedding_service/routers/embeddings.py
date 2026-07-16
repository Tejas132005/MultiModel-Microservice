from fastapi import APIRouter, Depends, HTTPException
from embedding_service.schemas.embedding import (
    EmbedRequest, EmbedResponse, RebuildRequest, RebuildResponse,
    CollectionListResponse, EmbeddingStatusResponse, DeleteCollectionResponse
)
from embedding_service.services.embedding_service import EmbeddingService
from embedding_service.dependencies import get_embedding_service

router = APIRouter(prefix="/embedding", tags=["Embeddings"])

@router.post("/embed", response_model=EmbedResponse)
async def embed(
    request: EmbedRequest,
    service: EmbeddingService = Depends(get_embedding_service)
):
    try:
        return await service.embed_document(request.document_id, request.file_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding failed: {e}")

@router.post("/rebuild", response_model=RebuildResponse)
async def rebuild(
    request: RebuildRequest,
    service: EmbeddingService = Depends(get_embedding_service)
):
    try:
        return await service.rebuild_embeddings(
            request.document_id, request.file_path, request.chunk_size, request.chunk_overlap
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rebuild failed: {e}")

@router.delete("/collection", response_model=DeleteCollectionResponse)
async def delete_collection(
    collection_name: str,
    service: EmbeddingService = Depends(get_embedding_service)
):
    return await service.delete_collection(collection_name)

@router.get("/collections", response_model=CollectionListResponse)
async def list_collections(
    service: EmbeddingService = Depends(get_embedding_service)
):
    return await service.list_collections()

@router.get("/status", response_model=EmbeddingStatusResponse)
async def status(
    service: EmbeddingService = Depends(get_embedding_service)
):
    return await service.get_status()
