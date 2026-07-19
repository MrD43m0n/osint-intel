from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.utils.time_utils import utcnow

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.alert import Alert
from app.schemas.alert import AlertOut, AlertListResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"], dependencies=[Depends(get_current_user)])

MAX_LIMIT = 500

@router.get("", response_model=AlertListResponse)
def list_alerts(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=MAX_LIMIT),
    severity: Optional[str] = None,
    status: Optional[str] = "active",
):
    query = db.query(Alert)

    if severity:
        query = query.filter(Alert.severity == severity)
    if status:
        query = query.filter(Alert.status == status)

    total = query.count()
    alerts = query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "alerts": alerts,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }

@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    return alert

@router.patch("/{alert_id}/review")
def review_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert:
        alert.status = "reviewed"
        alert.reviewed_at = utcnow()
        db.commit()
    return {"status": "ok"}
