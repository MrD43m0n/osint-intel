from datetime import datetime
from pydantic import BaseModel
from typing import Optional
import uuid


class FileOut(BaseModel):
    id: uuid.UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    thumbnail_url: Optional[str] = None
    download_url: str
    incident_id: Optional[uuid.UUID] = None
    event_id: Optional[int] = None
    description: Optional[str] = None
    uploaded_by_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    files: list[FileOut]
    total: int
