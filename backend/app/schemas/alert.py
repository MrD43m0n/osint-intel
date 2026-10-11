from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class AlertCreate(BaseModel):
    event_id: Optional[int] = None
    severity: str
    message: str
    risk_score: float = 0.0
    status: Optional[str] = "active"


class AlertUpdate(BaseModel):
    event_id: Optional[int] = None
    severity: Optional[str] = None
    message: Optional[str] = None
    risk_score: Optional[float] = None
    status: Optional[str] = None
    reviewed_at: Optional[datetime] = None


class AlertOut(BaseModel):
    id: int
    event_id: Optional[int] = None
    severity: str
    message: str
    risk_score: float
    status: str
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AlertListResponse(BaseModel):
    alerts: List[AlertOut]
    total: int
    page: int
    page_size: int
