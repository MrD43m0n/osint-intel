from sqlalchemy import Column, Integer, String, Text, Float, DateTime, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB

from app.utils.time_utils import utcnow
from app.core.database import Base

class ExternalEvent(Base):
    __tablename__ = "external_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(50), nullable=False, index=True)
    external_id = Column(String(255), nullable=False, index=True)
    event_type = Column(String(100), index=True)
    title = Column(String(500))
    description = Column(Text)
    status = Column(String(50), index=True)
    severity = Column(String(50))
    lat = Column(Float)
    lng = Column(Float)
    location_text = Column(String(500))
    region = Column(String(100))
    province = Column(String(100))
    district = Column(String(100))
    url = Column(String(1000))
    data = Column(JSONB)
    published_at = Column(DateTime, nullable=True, index=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_external_source_id"),
    )
