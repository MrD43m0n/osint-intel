import logging
from datetime import timedelta
from typing import Optional
from app.utils.time_utils import utcnow
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.services.sitrep_service import generate_sitrep
from app.models.sitrep import (
    Source, SourceReliability, Watchlist, AlertRule, OperatorAction, SituationReport,
)
from app.schemas.sitrep import (
    SourceCreate, SourceOut, SourceReliabilityCreate, SourceReliabilityOut,
    WatchlistCreate, WatchlistOut, AlertRuleCreate, AlertRuleOut,
    OperatorActionCreate, OperatorActionOut, SitrepCreate, SitrepOut,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sitrep", tags=["Situation Report"])

@router.get("/reports", response_model=list[SitrepOut])
def list_reports(report_type: Optional[str] = None, limit: int = Query(20, le=100), db: Session = Depends(get_db)):
    query = db.query(SituationReport)
    if report_type:
        query = query.filter(SituationReport.report_type == report_type)
    return query.order_by(SituationReport.created_at.desc()).limit(limit).all()

@router.get("/reports/{report_id}", response_model=SitrepOut)
def get_report(report_id: str, db: Session = Depends(get_db)):
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    return report

@router.post("/reports", response_model=SitrepOut)
def create_report(data: SitrepCreate, db: Session = Depends(get_db)):
    report = generate_sitrep(db, incident_id=data.incident_id, event_ids=data.event_ids,
                             scope=data.scope, operator_id=data.operator_id)
    return report

@router.get("/reports/{report_id}/text")
def get_report_text(report_id: str, db: Session = Depends(get_db)):
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    return {"text": report.to_text(), "id": report.id, "title": report.title}

@router.get("/reports/{report_id}/pdf")
def get_report_pdf(report_id: str, db: Session = Depends(get_db)):
    from fastapi.responses import PlainTextResponse
    report = db.query(SituationReport).filter(SituationReport.id == report_id).first()
    if not report:
        raise HTTPException(404, "Reporte no encontrado")
    from app.services.sitrep_enhanced import generate_pdf_text
    text = generate_pdf_text(report)
    return PlainTextResponse(
        content=text,
        media_type="text/plain",
        headers={
            "Content-Disposition": f'attachment; filename="sitrep_{report.id}.txt"',
        },
    )

@router.post("/generate", response_model=SitrepOut)
def generate_sitrep_enhanced(
    scope: str = Query("general", pattern="^(general|criticos|region|threat|24h)$"),
    region: Optional[str] = None,
    threat_type: Optional[str] = None,
    incident_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.sitrep_enhanced import generate_sitrep_text
    if scope == "24h":
        cutoff = utcnow() - timedelta(hours=24)
        db.query(SituationReport).filter(SituationReport.created_at >= cutoff).all()
        scope_use = "general"
    else:
        scope_use = scope
    report = generate_sitrep_text(
        db, scope=scope_use,
        incident_id=incident_id,
        region=region,
        threat_type=threat_type,
        operator_id=current_user.username,
    )
    return report

# -- Sources --
@router.get("/sources", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).order_by(Source.name).all()

@router.post("/sources", response_model=SourceOut)
def create_source(data: SourceCreate, db: Session = Depends(get_db)):
    source = Source(**data.model_dump())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source

# -- Source Reliability --
@router.get("/reliability", response_model=list[SourceReliabilityOut])
def list_reliability(db: Session = Depends(get_db)):
    return db.query(SourceReliability).order_by(SourceReliability.created_at.desc()).limit(100).all()

@router.post("/reliability", response_model=SourceReliabilityOut)
def create_reliability(data: SourceReliabilityCreate, db: Session = Depends(get_db)):
    entry = SourceReliability(**data.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

# -- Watchlists --
@router.get("/watchlists", response_model=list[WatchlistOut])
def list_watchlists(db: Session = Depends(get_db)):
    return db.query(Watchlist).order_by(Watchlist.name).all()

@router.post("/watchlists", response_model=WatchlistOut)
def create_watchlist(data: WatchlistCreate, db: Session = Depends(get_db)):
    wl = Watchlist(**data.model_dump())
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return wl

@router.delete("/watchlists/{watchlist_id}")
def delete_watchlist(watchlist_id: str, db: Session = Depends(get_db)):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id).first()
    if not wl:
        raise HTTPException(404, "Watchlist no encontrada")
    db.delete(wl)
    db.commit()
    return {"ok": True}

# -- Alert Rules --
@router.get("/alert-rules", response_model=list[AlertRuleOut])
def list_alert_rules(db: Session = Depends(get_db)):
    return db.query(AlertRule).order_by(AlertRule.name).all()

@router.post("/alert-rules", response_model=AlertRuleOut)
def create_alert_rule(data: AlertRuleCreate, db: Session = Depends(get_db)):
    rule = AlertRule(**data.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule

@router.patch("/alert-rules/{rule_id}/toggle")
def toggle_alert_rule(rule_id: str, db: Session = Depends(get_db)):
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(404, "Regla no encontrada")
    rule.is_active = not rule.is_active
    db.commit()
    return {"id": rule.id, "is_active": rule.is_active}

# -- Operator Actions --
@router.get("/actions", response_model=list[OperatorActionOut])
def list_actions(incident_id: Optional[str] = None, limit: int = Query(50, le=200), db: Session = Depends(get_db)):
    query = db.query(OperatorAction)
    if incident_id:
        query = query.filter(OperatorAction.incident_id == incident_id)
    return query.order_by(OperatorAction.created_at.desc()).limit(limit).all()

@router.post("/actions", response_model=OperatorActionOut)
def create_action(data: OperatorActionCreate, db: Session = Depends(get_db)):
    action = OperatorAction(**data.model_dump())
    db.add(action)
    db.commit()
    db.refresh(action)
    return action
