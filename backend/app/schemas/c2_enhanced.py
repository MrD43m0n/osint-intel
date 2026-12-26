from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class RiskSignalResult(BaseModel):
    score: float = Field(..., ge=0, le=100)
    weight: float = Field(..., ge=0, le=1)
    reason: str
    evidence: list[str] = []


class RiskEvaluationRequest(BaseModel):
    incident_id: str


class RiskEvaluationResponse(BaseModel):
    incident_id: str
    risk_score: float = Field(..., ge=0, le=100)
    severity: str
    confidence: float = Field(..., ge=0, le=1)
    risk_summary: str
    recommendation: str
    signals: dict[str, RiskSignalResult]


class RiskSignalOut(BaseModel):
    signal_name: str
    score: float
    weight: float
    reason: str
    evidence: list[str]


class RiskDetailResponse(BaseModel):
    incident_id: str
    risk_score: float
    severity: str
    confidence: float
    risk_summary: str
    recommendation: str
    components: dict[str, float]
    signals: list[RiskSignalOut]
    updated_at: datetime


class CorrelationRunRequest(BaseModel):
    time_window_minutes: int = 120
    distance_km: float = 10.0
    min_similarity: float = 0.45


class CorrelationGroupOut(BaseModel):
    id: UUID
    correlation_score: float
    event_ids: list[str]
    incident_ids: list[str]
    main_incident_id: Optional[UUID] = None
    primary_type: Optional[str] = None
    primary_location: Optional[str] = None
    source_count: int
    time_span_minutes: Optional[float] = None
    is_consolidated: bool
    created_at: datetime

    class Config:
        from_attributes = True


class CampaignDetectionOut(BaseModel):
    id: str
    campaign_risk: str
    coordinated_behavior_score: float
    event_ids: list[str]
    incident_ids: list[str]
    narrative_cluster: Optional[str] = None
    source_count: int
    reason: Optional[str] = None
    recommended_action: Optional[str] = None
    is_reviewed: bool

    class Config:
        from_attributes = True


class EntityOut(BaseModel):
    id: str
    entity_type: str
    name: str
    normalized_name: str
    category: str
    description: Optional[str] = None
    mention_count: int
    first_seen_at: datetime
    last_seen_at: datetime

    class Config:
        from_attributes = True


class RelationshipEdgeOut(BaseModel):
    id: str
    source_entity_id: str
    target_entity_id: str
    relationship_type: str
    strength: float
    context: Optional[str] = None
    mention_count: int

    class Config:
        from_attributes = True


class GraphQueryResponse(BaseModel):
    entities: list[EntityOut]
    relationships: list[RelationshipEdgeOut]


class DecisionLogOut(BaseModel):
    id: UUID
    incident_id: UUID
    decision_type: str
    title: str
    description: Optional[str] = None
    operator: Optional[str] = None
    previous_state: Optional[Any] = None
    new_state: Optional[Any] = None
    risk_score_before: Optional[float] = None
    risk_score_after: Optional[float] = None
    duration_minutes: Optional[int] = None
    result: Optional[str] = None
    outcome: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DecisionLogCreate(BaseModel):
    incident_id: str
    decision_type: str
    title: str
    description: str
    operator: Optional[str] = None
    previous_state: Optional[Any] = None
    new_state: Optional[Any] = None
    risk_score_before: Optional[float] = None
    risk_score_after: Optional[float] = None
    duration_minutes: Optional[int] = None
    result: Optional[str] = None


class HotzoneOut(BaseModel):
    lat: float
    lng: float
    region: Optional[str] = None
    province: Optional[str] = None
    district: Optional[str] = None
    incident_count: int
    avg_risk_score: float
    max_severity: str
    top_types: list[str]


class IncidentTimelineEntry(BaseModel):
    id: UUID  # el modelo guarda UUID; con str la respuesta daba 500 (PR-89)
    action: str
    description: Optional[str] = None
    operator: Optional[str] = None
    previous_severity: Optional[str] = None
    new_severity: Optional[str] = None
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
