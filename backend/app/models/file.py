import uuid
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, BigInteger
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
from app.utils.time_utils import utcnow


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    original_filename = Column(String(512), nullable=False)
    stored_filename = Column(String(256), nullable=False)
    mime_type = Column(String(128), nullable=False)
    size_bytes = Column(BigInteger, nullable=False)
    storage_path = Column(String(512), nullable=False)
    thumbnail_path = Column(String(512), nullable=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="SET NULL"), nullable=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True, index=True)
    description = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

    @property
    def download_url(self) -> str:
        # Ruta autenticada de descarga (GET /files/{id}/download). El esquema FileOut la exige.
        return f"/files/{self.id}/download"
