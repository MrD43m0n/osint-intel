from sqlalchemy import Column, Integer, String, Text, DateTime

from app.utils.time_utils import utcnow
from app.core.database import Base

class RawItem(Base):
    __tablename__ = "raw_items"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    content = Column(Text)
    url = Column(String)
    source = Column(String, index=True)
    published_at = Column(DateTime, nullable=True)
    collected_at = Column(DateTime, default=utcnow, index=True)

    content_hash = Column(String, nullable=True, index=True)
    pipeline_trace_id = Column(String, nullable=True, index=True)