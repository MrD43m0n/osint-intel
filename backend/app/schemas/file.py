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
    download_url: str = ""
    incident_id: Optional[uuid.UUID] = None
    event_id: Optional[int] = None
    description: Optional[str] = None
    uploaded_by_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def from_orm_file(cls, db_file) -> "FileOut":
        file_id = db_file.id
        download = f"/api/files/{file_id}/download"
        thumb = None
        if db_file.thumbnail_path:
            thumb = f"/api/files/{file_id}/download?variant=thumb"
        return cls(
            id=file_id,
            original_filename=db_file.original_filename,
            mime_type=db_file.mime_type,
            size_bytes=db_file.size_bytes,
            thumbnail_url=thumb,
            download_url=download,
            incident_id=db_file.incident_id,
            event_id=db_file.event_id,
            description=db_file.description,
            uploaded_by_id=db_file.uploaded_by_id,
            created_at=db_file.created_at,
        )


class FileListResponse(BaseModel):
    files: list[FileOut]
    total: int
