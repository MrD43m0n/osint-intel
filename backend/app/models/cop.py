from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Boolean, ForeignKey, JSON, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.utils.time_utils import utcnow
import uuid
from app.core.database import Base

class Incident(Base):
    __tablename__ = "cop_incidents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    external_id = Column(String, nullable=True, index=True)

    incident_type = Column(String, index=True)
    title = Column(String)
    description = Column(Text)
    status = Column(String, default="nuevo", index=True)

    severity = Column(String, default="informativo", index=True)
    confidence = Column(Float, default=0.0)

    source_system = Column(String, index=True)
    source_url = Column(Text, nullable=True)
    source_name = Column(String, nullable=True)

    location_text = Column(String, nullable=True)
    region = Column(String, nullable=True, index=True)
    province = Column(String, nullable=True, index=True)
    district = Column(String, nullable=True, index=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    geom = Column(Text, nullable=True)

    affected_route = Column(String, nullable=True)
    route_impact = Column(String, nullable=True)

    risk_score = Column(Float, default=0.0, index=True)

    operator_notes = Column(Text, nullable=True)
    assigned_to = Column(String, nullable=True)

    related_incident_ids = Column(JSON, default=list)
    evidence_urls = Column(JSON, default=list)
    tags = Column(JSON, default=list)

    created_at = Column(DateTime, default=utcnow, index=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, index=True)
    confirmed_at = Column(DateTime, nullable=True)
    closed_at = Column(DateTime, nullable=True)
    created_by = Column(String, nullable=True)
    deleted_at = Column(DateTime, nullable=True, index=True)

    __table_args__ = (
        Index("idx_incidents_status_risk", "status", "risk_score"),
        Index("idx_incidents_type_status", "incident_type", "status"),
    )

class IncidentUpdate(Base):
    __tablename__ = "cop_incident_updates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)

    action = Column(String)
    description = Column(Text)
    previous_severity = Column(String, nullable=True)
    new_severity = Column(String, nullable=True)
    previous_status = Column(String, nullable=True)
    new_status = Column(String, nullable=True)

    operator = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow, index=True)

class IncidentSource(Base):
    __tablename__ = "cop_incident_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)

    source_type = Column(String)
    source_name = Column(String)
    url = Column(Text, nullable=True)
    title = Column(String, nullable=True)
    content_snippet = Column(Text, nullable=True)
    published_at = Column(DateTime, nullable=True)
    confidence = Column(Float, default=0.0)
    is_primary = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

class IncidentEvidence(Base):
    __tablename__ = "cop_incident_evidence"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)

    evidence_type = Column(String)
    url = Column(Text)
    description = Column(Text, nullable=True)
    uploaded_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class OperationalLayer(Base):
    __tablename__ = "cop_operational_layers"

    id = Column(String, primary_key=True)
    name = Column(String)
    description = Column(Text, nullable=True)
    category = Column(String, index=True)
    icon = Column(String, nullable=True)
    enabled_by_default = Column(Boolean, default=False)
    order = Column(Integer, default=0)
    source_endpoint = Column(String, nullable=True)
    render_type = Column(String, default="marker")
    style_config = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class LayerItem(Base):
    __tablename__ = "cop_layer_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    layer_id = Column(String, ForeignKey("cop_operational_layers.id", ondelete="CASCADE"), index=True)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("cop_layer_items.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=True, index=True)
    subcategory = Column(String, nullable=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    geometry = Column(JSON, nullable=True)
    properties = Column(JSON, nullable=True)
    icon = Column(String, nullable=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow, index=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

class CriticalAsset(Base):
    __tablename__ = "cop_critical_assets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    asset_type = Column(String, index=True)
    name = Column(String)
    description = Column(Text, nullable=True)
    sub_type = Column(String, nullable=True)
    lat = Column(Float)
    lng = Column(Float)
    region = Column(String, nullable=True, index=True)
    status = Column(String, default="operativo")
    capacity = Column(String, nullable=True)
    contact = Column(String, nullable=True)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class OwnUnit(Base):
    __tablename__ = "cop_own_units"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    unit_type = Column(String, index=True)
    name = Column(String)
    call_sign = Column(String, nullable=True)
    status = Column(String, default="disponible", index=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    region = Column(String, nullable=True, index=True)
    assigned_incident_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    eta_minutes = Column(Integer, nullable=True)
    distance_km = Column(Float, nullable=True)
    operator_name = Column(String, nullable=True)
    operator_contact = Column(String, nullable=True)
    capacity = Column(String, nullable=True)
    equipment = Column(JSON, default=list)
    last_communication = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class OperationalTask(Base):
    __tablename__ = "cop_operational_tasks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(String, index=True)
    unit_id = Column(UUID(as_uuid=True), ForeignKey("cop_own_units.id", ondelete="SET NULL"), nullable=True)

    title = Column(String)
    description = Column(Text, nullable=True)
    priority = Column(String, default="media")
    status = Column(String, default="pendiente")
    assigned_to = Column(String, nullable=True)
    created_by = Column(String, nullable=True)
    due_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class DecisionRecommendation(Base):
    __tablename__ = "cop_decision_recommendations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), index=True)

    trigger_type = Column(String, index=True)
    title = Column(String)
    description = Column(Text)
    priority = Column(String, default="media")
    is_applied = Column(Boolean, default=False)
    applied_by = Column(String, nullable=True)
    applied_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class Geofence(Base):
    __tablename__ = "cop_geofences"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String)
    description = Column(Text, nullable=True)
    geofence_type = Column(String, index=True)
    geometry = Column(Text)
    region = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    alert_on_entry = Column(Boolean, default=False)
    alert_on_exit = Column(Boolean, default=False)
    color = Column(String, nullable=True)
    created_at = Column(DateTime, default=utcnow)

class GeofenceState(Base):
    __tablename__ = "cop_geofence_states"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    geofence_id = Column(UUID(as_uuid=True), ForeignKey("cop_geofences.id", ondelete="CASCADE"), index=True, nullable=False)
    entity_type = Column(String, index=True, nullable=False)
    entity_id = Column(String, index=True, nullable=False)
    inside = Column(Boolean, default=False, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    created_at = Column(DateTime, default=utcnow)

    __table_args__ = (
        UniqueConstraint("geofence_id", "entity_type", "entity_id", name="uq_geofence_state_entity"),
    )

class RouteImpact(Base):
    __tablename__ = "cop_route_impacts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("cop_incidents.id", ondelete="CASCADE"), nullable=True, index=True)

    route_name = Column(String)
    route_type = Column(String)
    impact_level = Column(String, default="bajo")
    description = Column(Text, nullable=True)
    affected_from = Column(String, nullable=True)
    affected_to = Column(String, nullable=True)
    alternative_route = Column(Text, nullable=True)
    geometry = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    deleted_at = Column(DateTime, nullable=True, index=True)

class CopSnapshot(Base):
    __tablename__ = "cop_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_type = Column(String, index=True)
    data = Column(JSON)
    incident_count = Column(Integer, default=0)
    critical_count = Column(Integer, default=0)
    resource_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow, index=True)
