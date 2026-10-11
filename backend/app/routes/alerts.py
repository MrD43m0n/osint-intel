from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from app.utils.time_utils import utcnow

from app.core.database import get_db
from app.core.auth import get_current_user, write_requires_analyst
from app.models.alert import Alert
from app.schemas.alert import AlertCreate, AlertOut, AlertListResponse, AlertUpdate

router = APIRouter(prefix="/alerts", tags=["Alerts"], dependencies=[Depends(get_current_user), Depends(write_requires_analyst)])

MAX_LIMIT = 500


@router.get("", response_model=AlertListResponse)
def list_alerts(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=MAX_LIMIT),
    severity: Optional[str] = None,
    status: Optional[str] = "active",
    include_deleted: bool = False,
):
    query = db.query(Alert)

    if not include_deleted:
        query = query.filter(Alert.deleted_at.is_(None))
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
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    return alert


@router.post("", response_model=AlertOut, status_code=201)
def create_alert(data: AlertCreate, db: Session = Depends(get_db)):
    alert = Alert(**data.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(alert_id: int, data: AlertUpdate, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(alert, field, value)
    if alert.status == "reviewed" and not alert.reviewed_at:
        alert.reviewed_at = utcnow()
    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/{alert_id}", status_code=204)
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    alert.deleted_at = utcnow()
    db.commit()


@router.post("/{alert_id}/restore", response_model=AlertOut)
def restore_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    alert.deleted_at = None
    db.commit()
    db.refresh(alert)
    return alert


@router.patch("/{alert_id}/review")
def review_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert:
        alert.status = "reviewed"
        alert.reviewed_at = utcnow()
        db.commit()
    return {"status": "ok"}
