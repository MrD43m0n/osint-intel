from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.utils.time_utils import utcnow
import uuid
from app.core.database import Base

class Source(Base):
    __tablename__ = "sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)
    url = Column(Text, nullable=True)
    reliability_score = Column(Float, default=0.5)
    is_active = Column(Boolean, default=True)
    last_fetch_at = Column(DateTime, nullable=True)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=utcnow)

class SourceReliability(Base):
    __tablename__ = "source_reliability"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_name = Column(String, nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True)
    reliability_score = Column(Float, default=0.5)
    verification_status = Column(String, default="pendiente")
    verified_by = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class Watchlist(Base):
    __tablename__ = "watchlists"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    entity_type = Column(String, nullable=False)
    entity_value = Column(String, nullable=False)
    risk_threshold = Column(Float, default=0.6)
    is_active = Column(Boolean, default=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

class AlertRule(Base):
    __tablename__ = "alert_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    rule_type = Column(String, nullable=False)
    condition = Column(JSON, nullable=False)
    severity = Column(String, default="medio")
    is_active = Column(Boolean, default=True)
    notify_channels = Column(JSON, default=list)
    cooldown_minutes = Column(Integer, default=30)
    last_triggered_at = Column(DateTime, nullable=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class OperatorAction(Base):
    __tablename__ = "operator_actions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True)
    operator = Column(String, nullable=False)
    action = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    result = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class SituationReport(Base):
    __tablename__ = "cop_sitrep_reports"

    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    report_type = Column(String, nullable=False, index=True)
    generated_by = Column(String, nullable=False)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="SET NULL"), nullable=True)
    event_ids = Column(JSON, default=list)
    data_json = Column(JSON, nullable=False)
    summary = Column(Text, nullable=True)
    risk_level = Column(String, nullable=True)
    avg_risk_score = Column(Float, default=0.0)
    max_risk_score = Column(Float, default=0.0)
    total_events = Column(Integer, default=0)
    is_published = Column(Boolean, default=False)
    published_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    def to_text(self) -> str:
        from app.services.sitrep_service import get_sitrep_text
        return get_sitrep_text(self)
