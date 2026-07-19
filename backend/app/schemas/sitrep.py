from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime
import uuid


class SourceCreate(BaseModel):
    name: str
    type: str
    url: Optional[str] = None
    reliability_score: float = 0.5


class SourceOut(BaseModel):
    id: uuid.UUID
    name: str
    type: str
    url: Optional[str] = None
    reliability_score: float
    is_active: bool
    last_fetch_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SourceReliabilityCreate(BaseModel):
    source_name: str
    event_id: Optional[int] = None
    reliability_score: float = 0.5
    verification_status: str = "pendiente"
    notes: Optional[str] = None


class SourceReliabilityOut(BaseModel):
    id: uuid.UUID
    source_name: str
    event_id: Optional[int] = None
    reliability_score: float
    verification_status: str
    verified_by: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class WatchlistCreate(BaseModel):
    name: str
    description: Optional[str] = None
    entity_type: str
    entity_value: str
    risk_threshold: float = 0.6


class WatchlistOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    entity_type: str
    entity_value: str
    risk_threshold: float
    is_active: bool
    created_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AlertRuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    rule_type: str
    condition: dict
    severity: str = "medio"
    notify_channels: list[str] = []
    cooldown_minutes: int = 30


class AlertRuleOut(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    rule_type: str
    condition: Any
    severity: str
    is_active: bool
    notify_channels: list[Any]
    cooldown_minutes: int
    last_triggered_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class OperatorActionCreate(BaseModel):
    incident_id: str
    event_id: Optional[int] = None
    operator: str
    action: str
    description: Optional[str] = None
    previous_state: Optional[dict] = None
    new_state: Optional[dict] = None
    duration_minutes: Optional[int] = None
    result: Optional[str] = None


class OperatorActionOut(BaseModel):
    id: uuid.UUID
    incident_id: uuid.UUID
    event_id: Optional[int] = None
    operator: str
    action: str
    description: Optional[str] = None
    previous_state: Optional[Any] = None
    new_state: Optional[Any] = None
    duration_minutes: Optional[int] = None
    result: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SitrepCreate(BaseModel):
    incident_id: Optional[str] = None
    event_ids: list[int] = []
    scope: str = "general"
    operator_id: Optional[str] = None


class SitrepOut(BaseModel):
    id: str
    title: str
    report_type: str
    generated_by: str
    incident_id: Optional[uuid.UUID] = None
    event_ids: list[Any] = []
    data_json: Any
    summary: Optional[str] = None
    risk_level: Optional[str] = None
    avg_risk_score: float
    max_risk_score: float
    total_events: int
    is_published: bool
    published_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
