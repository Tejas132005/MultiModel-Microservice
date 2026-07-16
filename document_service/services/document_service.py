import os
import shutil
import uuid
import time
from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from loguru import logger
import PyPDF2

from document_service.models import DocumentModel
from document_service.schemas.document import DocumentUploadResponse, DocumentResponse, DocumentListResponse
from document_service.config import Settings

class DocumentService:
    def __init__(self, db: AsyncSession, settings: Settings):
        self.db = db
        self.settings = settings
        os.makedirs(self.settings.UPLOAD_DIR, exist_ok=True)

    async def upload_document(self, file: UploadFile) -> DocumentUploadResponse:
        start_time = time.time()
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(self.settings.UPLOAD_DIR, unique_filename)

        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"Failed to upload file {file.filename}: {str(e)}")
            raise HTTPException(status_code=500, detail="Could not save file to disk.")

        file_size = os.path.getsize(file_path)
        page_count = None

        if file_ext.lower() == '.pdf':
            try:
                with open(file_path, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
                    page_count = len(reader.pages)
            except Exception as e:
                logger.warning(f"Could not read PDF pages for {file.filename}: {str(e)}")

        new_doc = DocumentModel(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=os.path.abspath(file_path),
            file_size=file_size,
            content_type=file.content_type,
            page_count=page_count
        )
        self.db.add(new_doc)
        await self.db.commit()
        await self.db.refresh(new_doc)

        logger.info(f"Uploaded {file.filename} in {time.time() - start_time:.2f}s")
        
        return DocumentUploadResponse(
            message="Document uploaded successfully",
            document_id=new_doc.id,
            filename=new_doc.original_filename,
            file_path=new_doc.file_path,
            file_size=new_doc.file_size,
            upload_timestamp=new_doc.upload_timestamp
        )

    async def get_document(self, document_id: int) -> DocumentResponse:
        result = await self.db.execute(select(DocumentModel).where(DocumentModel.id == document_id))
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        return DocumentResponse.model_validate(doc)

    async def list_documents(self) -> DocumentListResponse:
        result = await self.db.execute(select(DocumentModel))
        docs = result.scalars().all()
        return DocumentListResponse(
            documents=[DocumentResponse.model_validate(d) for d in docs],
            total=len(docs),
        )

    async def delete_document(self, document_id: int) -> dict:
        result = await self.db.execute(select(DocumentModel).where(DocumentModel.id == document_id))
        doc = result.scalars().first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")

        try:
            if os.path.exists(doc.file_path):
                os.remove(doc.file_path)
        except Exception as e:
            logger.error(f"Error deleting file {doc.file_path}: {str(e)}")
        
        self.db.delete(doc)
        await self.db.commit()
        logger.info(f"Deleted document {document_id}")
        return {"message": "Document deleted successfully"}
