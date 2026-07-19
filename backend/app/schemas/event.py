from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List, Dict


class EventCreate(BaseModel):
    title: str
    type: str
    summary: str
    location: Optional[str] = None
    embedding: Optional[List[float]] = None


class EventUpdate(BaseModel):
    title: Optional[str] = None
    type: Optional[str] = None
    summary: Optional[str] = None
    location: Optional[str] = None
    risk_score: Optional[float] = None
    risk_level: Optional[str] = None
    mentions_count: Optional[int] = None
    source_diversity: Optional[int] = None
    spike_score: Optional[float] = None
    is_spike: Optional[bool] = None


class EventOut(BaseModel):
    id: int
    title: str
    type: str
    summary: str
    location: Optional[str]
    risk_score: float
    risk_level: str
    mentions_count: int
    source_diversity: int
    spike_score: float
    is_spike: bool
    created_at: datetime
    last_updated_at: datetime
    lat: Optional[float] = None
    lng: Optional[float] = None
    entities: Optional[Dict[str, List[str]]] = None

    class Config:
        from_attributes = True


class EventListResponse(BaseModel):
    events: List[EventOut]
    total: int
    page: int
    page_size: int
