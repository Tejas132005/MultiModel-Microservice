from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from datetime import datetime

class DocumentUploadResponse(BaseModel):
    message: str
    document_id: int
    filename: str
    file_path: str
    file_size: int
    upload_timestamp: datetime

class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    content_type: Optional[str] = None
    page_count: Optional[int] = None
    upload_timestamp: datetime
    status: str = "uploaded"

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
