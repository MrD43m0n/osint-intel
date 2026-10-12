from sqlalchemy import Column, Integer, String, Text, DateTime

from app.utils.time_utils import utcnow
from app.core.database import Base


class ExternalEventLink(Base):
    """Enlace entre un ``external_event`` y el ``event`` del pipeline central.

    Permite que el puente sea idempotente (un external_event se enlaza una
    sola vez) y auditables los fallos sin tocar la tabla ``external_events``
    (que es de sólo lectura para el puente).
    """

    __tablename__ = "external_event_links"

    id = Column(Integer, primary_key=True, index=True)
    external_event_id = Column(Integer, nullable=False, unique=True, index=True)
    event_id = Column(Integer, nullable=True, index=True)
    status = Column(String(20), nullable=False, default="pending")  # success|skipped|error
    error = Column(Text, nullable=True)
    bridged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
