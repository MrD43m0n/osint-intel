from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, Index

from app.utils.time_utils import utcnow
from app.core.database import Base

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String, index=True)
    type = Column(String, index=True)
    summary = Column(Text)

    location = Column(String, index=True, nullable=True)
    region = Column(String, index=True, nullable=True)
    district = Column(String, index=True, nullable=True)

    risk_score = Column(Float, default=0.0, index=True)
    risk_level = Column(String, default="bajo", index=True)

    mentions_count = Column(Integer, default=1)

    source_diversity = Column(Integer, default=1)

    spike_score = Column(Float, default=0.0)
    is_spike = Column(Boolean, default=False)

    created_at = Column(DateTime, default=utcnow, index=True)
    last_updated_at = Column(DateTime, default=utcnow, index=True)

    embedding = Column(Text, nullable=True)

    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)

    content_hash = Column(String, nullable=True, index=True)
    pipeline_trace_id = Column(String, nullable=True, index=True)

    __table_args__ = (
        Index("idx_events_type_risk", "type", "risk_level"),
        Index("idx_events_risk_updated", "risk_level", "last_updated_at"),
        Index("idx_events_location_type", "location", "type"),
        Index("idx_events_spike_risk", "is_spike", "risk_score"),
    )
