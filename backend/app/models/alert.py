from sqlalchemy import Column, Integer, String, Text, DateTime, Float

from app.utils.time_utils import utcnow
from app.core.database import Base

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, nullable=True, index=True)

    severity = Column(String, index=True)  # medio, alto, critico
    message = Column(Text)

    risk_score = Column(Float, nullable=True)

    status = Column(String, default="active", index=True)
    created_at = Column(DateTime, default=utcnow, index=True)
    reviewed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)