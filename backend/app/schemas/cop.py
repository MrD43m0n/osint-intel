from datetime import datetime

from pydantic import BaseModel, Field
from typing import Optional, Any

from app.utils.time_utils import utcnow
import uuid

class IncidentCreate(BaseModel):
    incident_type: str
    title: str
    description: Optional[str] = None
    external_id: Optional[str] = None
    source_system: str = "manual"
    source_url: Optional[str] = None
    source_name: Optional[str] = None
    location_text: Optional[str] = None
    region: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    severity: str = "informativo"
    confidence: float = 0.0
    tags: list[str] = []
    evidence_urls: list[str] = []

class IncidentUpdateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    confidence: Optional[float] = None
    operator_notes: Optional[str] = None
    assigned_to: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None

class IncidentOut(BaseModel):
    id: uuid.UUID
    external_id: Optional[str] = None
    incident_type: str
    title: str
    description: Optional[str] = None
    status: str
    severity: str
    confidence: float
    source_system: str
    source_url: Optional[str] = None
    source_name: Optional[str] = None
    location_text: Optional[str] = None
    region: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    affected_route: Optional[str] = None
    route_impact: Optional[str] = None
    risk_score: float
    operator_notes: Optional[str] = None
    assigned_to: Optional[str] = None
    related_incident_ids: list[Any] = []
    evidence_urls: list[str] = []
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime
    confirmed_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    created_by: Optional[str] = None

    class Config:
        from_attributes = True

class IncidentListResponse(BaseModel):
    incidents: list[IncidentOut]
    total: int
    page: int
    page_size: int

class IncidentUpdateOut(BaseModel):
    id: uuid.UUID
    incident_id: uuid.UUID
    action: str
    description: Optional[str] = None
    previous_severity: Optional[str] = None
    new_severity: Optional[str] = None
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    operator: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class IncidentSourceOut(BaseModel):
    id: uuid.UUID
    incident_id: uuid.UUID
    source_type: str
    source_name: str
    url: Optional[str] = None
    title: Optional[str] = None
    content_snippet: Optional[str] = None
    published_at: Optional[datetime] = None
    confidence: float
    is_primary: bool

    class Config:
        from_attributes = True

class IncidentEvidenceOut(BaseModel):
    id: uuid.UUID
    incident_id: uuid.UUID
    evidence_type: str
    url: str
    description: Optional[str] = None
    uploaded_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class IncidentDetail(IncidentOut):
    updates: list[IncidentUpdateOut] = []
    sources: list[IncidentSourceOut] = []
    evidence: list[IncidentEvidenceOut] = []

class OperationalLayerCreate(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    category: str
    icon: Optional[str] = None
    enabled_by_default: bool = False
    order: int = 0
    source_endpoint: Optional[str] = None
    render_type: str = "marker"
    style_config: Optional[dict] = None

class OperationalLayerUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    icon: Optional[str] = None
    enabled_by_default: Optional[bool] = None
    order: Optional[int] = None
    source_endpoint: Optional[str] = None
    render_type: Optional[str] = None
    style_config: Optional[dict] = None

class OperationalLayerOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    category: str
    icon: Optional[str] = None
    enabled_by_default: bool
    order: int
    source_endpoint: Optional[str] = None
    render_type: str
    style_config: Optional[dict] = None

    class Config:
        from_attributes = True

class CriticalAssetCreate(BaseModel):
    asset_type: str
    name: str
    description: Optional[str] = None
    sub_type: Optional[str] = None
    lat: float
    lng: float
    region: Optional[str] = None
    status: str = "operativo"
    capacity: Optional[str] = None
    contact: Optional[str] = None
    tags: list[Any] = []

class CriticalAssetUpdate(BaseModel):
    asset_type: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    sub_type: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    region: Optional[str] = None
    status: Optional[str] = None
    capacity: Optional[str] = None
    contact: Optional[str] = None
    tags: Optional[list[Any]] = None

class CriticalAssetOut(BaseModel):
    id: uuid.UUID
    asset_type: str
    name: str
    description: Optional[str] = None
    sub_type: Optional[str] = None
    lat: float
    lng: float
    region: Optional[str] = None
    status: str
    capacity: Optional[str] = None
    contact: Optional[str] = None
    tags: list[Any] = []

    class Config:
        from_attributes = True

class OwnUnitCreate(BaseModel):
    unit_type: str
    name: str
    call_sign: Optional[str] = None
    status: str = "disponible"
    lat: Optional[float] = None
    lng: Optional[float] = None
    region: Optional[str] = None
    operator_name: Optional[str] = None
    operator_contact: Optional[str] = None
    capacity: Optional[str] = None
    equipment: list[str] = []

class OwnUnitUpdate(BaseModel):
    unit_type: Optional[str] = None
    name: Optional[str] = None
    call_sign: Optional[str] = None
    status: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    region: Optional[str] = None
    assigned_incident_id: Optional[uuid.UUID] = None
    eta_minutes: Optional[int] = None
    distance_km: Optional[float] = None
    operator_name: Optional[str] = None
    operator_contact: Optional[str] = None
    capacity: Optional[str] = None
    equipment: Optional[list[str]] = None
    last_communication: Optional[datetime] = None

class OwnUnitOut(BaseModel):
    id: uuid.UUID
    unit_type: str
    name: str
    call_sign: Optional[str] = None
    status: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    region: Optional[str] = None
    assigned_incident_id: Optional[uuid.UUID] = None
    eta_minutes: Optional[int] = None
    distance_km: Optional[float] = None
    operator_name: Optional[str] = None
    operator_contact: Optional[str] = None
    capacity: Optional[str] = None
    equipment: list[Any] = []
    last_communication: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class OperationalTaskCreate(BaseModel):
    incident_id: str
    unit_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    priority: str = "media"
    status: str = "pendiente"
    assigned_to: Optional[str] = None
    created_by: Optional[str] = None
    due_at: Optional[datetime] = None

class OperationalTaskUpdate(BaseModel):
    incident_id: Optional[str] = None
    unit_id: Optional[uuid.UUID] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    due_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

class OperationalTaskOut(BaseModel):
    id: uuid.UUID
    incident_id: str
    unit_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = None
    priority: str
    status: str
    assigned_to: Optional[str] = None
    created_by: Optional[str] = None
    due_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class RouteImpactCreate(BaseModel):
    incident_id: Optional[uuid.UUID] = None
    route_name: str
    route_type: str = "carretera"
    impact_level: str = "bajo"
    description: Optional[str] = None
    affected_from: Optional[str] = None
    affected_to: Optional[str] = None
    alternative_route: Optional[str] = None
    geometry: Optional[str] = None

class RouteImpactUpdate(BaseModel):
    incident_id: Optional[uuid.UUID] = None
    route_name: Optional[str] = None
    route_type: Optional[str] = None
    impact_level: Optional[str] = None
    description: Optional[str] = None
    affected_from: Optional[str] = None
    affected_to: Optional[str] = None
    alternative_route: Optional[str] = None
    geometry: Optional[str] = None

class RouteImpactOut(BaseModel):
    id: uuid.UUID
    incident_id: Optional[uuid.UUID] = None
    route_name: str
    route_type: str
    impact_level: str
    description: Optional[str] = None
    affected_from: Optional[str] = None
    affected_to: Optional[str] = None
    alternative_route: Optional[str] = None
    geometry: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class RecommendationCreate(BaseModel):
    incident_id: uuid.UUID
    trigger_type: str
    title: str
    description: Optional[str] = None
    priority: str = "media"
    is_applied: bool = False
    applied_by: Optional[str] = None
    applied_at: Optional[datetime] = None

class RecommendationUpdate(BaseModel):
    incident_id: Optional[uuid.UUID] = None
    trigger_type: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    is_applied: Optional[bool] = None
    applied_by: Optional[str] = None
    applied_at: Optional[datetime] = None

class DecisionRecommendationOut(BaseModel):
    id: uuid.UUID
    incident_id: uuid.UUID
    trigger_type: str
    title: str
    description: Optional[str] = None
    priority: str
    is_applied: bool
    applied_by: Optional[str] = None
    applied_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class LayerItemCreate(BaseModel):
    parent_id: Optional[uuid.UUID] = None
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    geometry: Optional[Any] = None
    properties: Optional[Any] = None
    icon: Optional[str] = None
    order: int = 0

class LayerItemUpdate(BaseModel):
    parent_id: Optional[uuid.UUID] = None
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    geometry: Optional[Any] = None
    properties: Optional[Any] = None
    icon: Optional[str] = None
    order: Optional[int] = None

class LayerItemOut(BaseModel):
    id: uuid.UUID
    layer_id: str
    parent_id: Optional[uuid.UUID] = None
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    geometry: Optional[Any] = None
    properties: Optional[Any] = None
    icon: Optional[str] = None
    order: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class GeofenceCreate(BaseModel):
    name: str
    description: Optional[str] = None
    geofence_type: str
    geometry: str
    region: Optional[str] = None
    alert_on_entry: bool = False
    alert_on_exit: bool = False
    color: Optional[str] = None

class GeofenceUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    geofence_type: Optional[str] = None
    geometry: Optional[str] = None
    region: Optional[str] = None
    is_active: Optional[bool] = None
    alert_on_entry: Optional[bool] = None
    alert_on_exit: Optional[bool] = None
    color: Optional[str] = None

class GeofenceOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    geofence_type: str
    geometry: str
    region: Optional[str] = None
    is_active: bool
    alert_on_entry: bool
    alert_on_exit: bool
    color: Optional[str] = None

    class Config:
        from_attributes = True

class CopKpiOut(BaseModel):
    active_incidents: int
    critical_alerts: int
    new_events_last_hour: int
    affected_routes: int
    available_resources: int
    confirmed_incidents: int
    evaluating_incidents: int
    active_hotspots: int

class CopSnapshotOut(BaseModel):
    id: uuid.UUID
    snapshot_type: str
    data: Any
    incident_count: int
    critical_count: int
    resource_count: int
    created_at: datetime

    class Config:
        from_attributes = True

class CopWsMessage(BaseModel):
    type: str
    data: dict[str, Any]
    timestamp: datetime = Field(default_factory=utcnow)
