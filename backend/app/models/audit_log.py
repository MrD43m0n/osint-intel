from sqlalchemy import Column, Integer, String, Text, DateTime

from app.utils.time_utils import utcnow
from app.core.database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True)
    username = Column(String, nullable=True)
    action = Column(String, nullable=False)
    resource = Column(String, nullable=True)
    detail = Column(Text, nullable=True)
    ip_address = Column(String, nullable=True)
    correlation_id = Column(String, nullable=True, index=True)
    outcome = Column(String, nullable=True, default="success")
    created_at = Column(DateTime, default=utcnow)
