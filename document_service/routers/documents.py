from fastapi import APIRouter, Depends, UploadFile, File, status
from document_service.schemas.document import DocumentUploadResponse, DocumentResponse, DocumentListResponse
from document_service.services.document_service import DocumentService
from document_service.dependencies import get_document_service

router = APIRouter(prefix="/documents", tags=["Documents"])

@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service)
):
    return await service.upload_document(file)

@router.get("", response_model=DocumentListResponse)
async def list_documents(
    service: DocumentService = Depends(get_document_service)
):
    return await service.list_documents()

@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    service: DocumentService = Depends(get_document_service)
):
    return await service.get_document(document_id)

@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    service: DocumentService = Depends(get_document_service)
):
    await service.delete_document(document_id)
