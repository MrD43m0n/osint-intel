from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.utils.time_utils import utcnow
import uuid
from app.core.database import Base

class Entity(Base):
    __tablename__ = "c2_entities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    entity_type = Column(String, index=True)
    name = Column(String, index=True)
    normalized_name = Column(String, index=True)
    category = Column(String, index=True)
    description = Column(Text, nullable=True)
    metadata_json = Column(JSON, default=dict)
    mention_count = Column(Integer, default=0)
    first_seen_at = Column(DateTime, default=utcnow)
    last_seen_at = Column(DateTime, default=utcnow)
    created_at = Column(DateTime, default=utcnow)

class EntityMention(Base):
    __tablename__ = "c2_entity_mentions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_id = Column(UUID(as_uuid=True), ForeignKey("c2_entities.id", ondelete="CASCADE"), index=True)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True, nullable=True)
    event_id = Column(Integer, ForeignKey("events.id", ondelete="CASCADE"), index=True, nullable=True)
    source_id = Column(UUID(as_uuid=True), ForeignKey("sources.id", ondelete="SET NULL"), nullable=True)

    mention_text = Column(String)
    context = Column(Text, nullable=True)
    confidence = Column(Float, default=0.5)
    role = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class RelationshipEdge(Base):
    __tablename__ = "c2_relationship_edges"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_entity_id = Column(UUID(as_uuid=True), ForeignKey("c2_entities.id", ondelete="CASCADE"), index=True)
    target_entity_id = Column(UUID(as_uuid=True), ForeignKey("c2_entities.id", ondelete="CASCADE"), index=True)
    relationship_type = Column(String, index=True)
    strength = Column(Float, default=0.5)
    context = Column(Text, nullable=True)
    first_seen_at = Column(DateTime, default=utcnow)
    last_seen_at = Column(DateTime, default=utcnow)
    mention_count = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)

class CorrelationGroup(Base):
    __tablename__ = "c2_correlation_groups"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    correlation_score = Column(Float, default=0.0)
    event_ids = Column(JSON, default=list)
    incident_ids = Column(JSON, default=list)
    main_incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="SET NULL"), nullable=True)
    primary_type = Column(String, nullable=True)
    primary_location = Column(String, nullable=True)
    narrative_keywords = Column(JSON, default=list)
    source_count = Column(Integer, default=0)
    time_span_minutes = Column(Float, nullable=True)
    is_consolidated = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class CampaignDetectionResult(Base):
    __tablename__ = "c2_campaign_detections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    campaign_risk = Column(String, default="low")
    coordinated_behavior_score = Column(Float, default=0.0)
    event_ids = Column(JSON, default=list)
    incident_ids = Column(JSON, default=list)
    narrative_cluster = Column(Text, nullable=True)
    source_count = Column(Integer, default=0)
    time_window_minutes = Column(Float, nullable=True)
    reason = Column(Text, nullable=True)
    recommended_action = Column(Text, nullable=True)
    is_reviewed = Column(Boolean, default=False)
    reviewed_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class DecisionLog(Base):
    __tablename__ = "c2_decision_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)
    decision_type = Column(String, index=True)
    title = Column(String)
    description = Column(Text)
    operator = Column(String, nullable=True)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    risk_score_before = Column(Float, nullable=True)
    risk_score_after = Column(Float, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    result = Column(String, nullable=True)
    outcome = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)
