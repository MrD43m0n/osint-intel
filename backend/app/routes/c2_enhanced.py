from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from datetime import timedelta
from app.utils.time_utils import utcnow
import uuid

from app.core.database import get_db
from app.core.auth import get_current_user, require_role, require_write_role
from app.core.config import settings
from app.core.rate_limiter import rate_limiter
from app.models.user import User
from app.schemas.c2_enhanced import (
    RiskEvaluationResponse, RiskDetailResponse, RiskSignalOut,
    CorrelationGroupOut, CampaignDetectionOut,
    EntityOut, RelationshipEdgeOut, GraphQueryResponse,
    DecisionLogOut, DecisionLogCreate, HotzoneOut,
    IncidentTimelineEntry,
)
from app.services.risk_engine_v2 import evaluate_incident
from app.services.correlation_engine_v2 import run_correlation, consolidate_group_to_incident
from app.services.graph_service import get_entity_graph, get_incident_graph
from app.models.cop import (
    Incident, IncidentUpdate, IncidentSource, IncidentEvidence,
    OwnUnit, OperationalTask,
)
from app.models.c2_graph import CorrelationGroup, CampaignDetectionResult, DecisionLog

# PR-02/PR-07: autenticación obligatoria; las escrituras exigen rol analyst.
router = APIRouter(
    prefix="/c2",
    tags=["C2 - Enhanced"],
    dependencies=[Depends(require_write_role("analyst"))],
)

# ─── RISK ──────────────────────────────────────────────────────────────

@router.post("/risk/evaluate/{incident_id}", response_model=RiskEvaluationResponse)
def evaluate_incident_risk(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    from app.services.risk_engine_v2 import evaluate_incident as eval_risk
    try:
        result = eval_risk(incident_id, db)
        incident = db.query(Incident).filter(Incident.id == incident_id).first()
        if incident:
            incident.risk_score = result["risk_score"]
            incident.severity = result["severity"]
            incident.confidence = result["confidence"]
            db.commit()

        signals_out = {}
        for name, sig in result["signals"].items():
            signals_out[name] = {
                "score": sig["score"],
                "weight": sig["weight"],
                "reason": sig["reason"],
                "evidence": sig["evidence"],
            }

        return RiskEvaluationResponse(
            incident_id=str(incident_id),
            risk_score=result["risk_score"],
            severity=result["severity"],
            confidence=result["confidence"],
            risk_summary=result["risk_summary"],
            recommendation=result["recommendation"],
            signals=signals_out,
        )
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(500, f"Error evaluando riesgo: {str(e)}")

@router.get("/risk/hotzones", response_model=list[HotzoneOut])
def get_hotzones(
    min_risk: float = Query(30, ge=0, le=100),
    db: Session = Depends(get_db),
):
    incidents = db.query(Incident).filter(
        Incident.status.in_(["nuevo", "en_evaluacion", "confirmado"]),
        Incident.risk_score >= min_risk,
        Incident.lat.isnot(None),
        Incident.lng.isnot(None),
    ).limit(500).all()

    zones = {}
    for inc in incidents:
        key = f"{inc.lat:.2f}_{inc.lng:.2f}"
        if key not in zones:
            zones[key] = {
                "lat": inc.lat,
                "lng": inc.lng,
                "region": inc.region,
                "province": inc.province,
                "district": inc.district,
                "incident_count": 0,
                "total_risk": 0,
                "max_severity": "informativo",
                "types": {},
            }
        z = zones[key]
        z["incident_count"] += 1
        z["total_risk"] += inc.risk_score or 0
        severity_order = {"critico": 5, "alto": 4, "medio": 3, "bajo": 2, "informativo": 1}
        if severity_order.get(inc.severity, 0) > severity_order.get(z["max_severity"], 0):
            z["max_severity"] = inc.severity
        z["types"][inc.incident_type] = z["types"].get(inc.incident_type, 0) + 1

    result = []
    for key, z in zones.items():
        top_types = sorted(z["types"].items(), key=lambda x: x[1], reverse=True)[:3]
        result.append(HotzoneOut(
            lat=z["lat"], lng=z["lng"],
            region=z["region"], province=z["province"], district=z["district"],
            incident_count=z["incident_count"],
            avg_risk_score=round(z["total_risk"] / z["incident_count"], 1),
            max_severity=z["max_severity"],
            top_types=[t[0] for t in top_types],
        ))

    return sorted(result, key=lambda x: x.avg_risk_score, reverse=True)[:50]

@router.get("/risk/{incident_id}", response_model=RiskDetailResponse)
def get_risk_detail(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incidente no encontrado")

    try:
        result = evaluate_incident(incident_id, db)
    except ValueError as e:
        raise HTTPException(404, str(e))

    signals_out = [
        RiskSignalOut(
            signal_name=name,
            score=sig["score"],
            weight=sig["weight"],
            reason=sig["reason"],
            evidence=sig["evidence"],
        )
        for name, sig in result["signals"].items()
    ]

    return RiskDetailResponse(
        incident_id=str(incident_id),
        risk_score=result["risk_score"],
        severity=result["severity"],
        confidence=result["confidence"],
        risk_summary=result["risk_summary"],
        recommendation=result["recommendation"],
        components={},
        signals=signals_out,
        updated_at=incident.updated_at,
    )

@router.get("/risk/signals/{incident_id}")
def get_risk_signals(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incidente no encontrado")
    try:
        result = evaluate_incident(incident_id, db)
    except ValueError as e:
        raise HTTPException(404, str(e))
    return {
        "incident_id": str(incident_id),
        "risk_score": result["risk_score"],
        "severity": result["severity"],
        "signals": result["signals"],
    }

# ─── CORRELATION ───────────────────────────────────────────────────────

@router.post("/correlation/run")
def run_correlation_endpoint(
    time_window_minutes: int = Query(120, ge=30),
    distance_km: float = Query(10.0, ge=1),
    min_similarity: float = Query(0.45, ge=0.1, le=1.0),
    db: Session = Depends(get_db),
):
    groups = run_correlation(db, time_window_minutes, distance_km, min_similarity)
    return {
        "groups_created": len(groups),
        "groups": [
            {
                "id": str(g.id),
                "score": g.correlation_score,
                "event_count": len(g.event_ids or []),
                "primary_type": g.primary_type,
                "primary_location": g.primary_location,
            }
            for g in groups
        ],
    }

@router.get("/correlation/groups", response_model=list[CorrelationGroupOut])
def list_correlation_groups(
    is_consolidated: Optional[bool] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(CorrelationGroup)
    if is_consolidated is not None:
        query = query.filter(CorrelationGroup.is_consolidated == is_consolidated)
    groups = query.order_by(CorrelationGroup.correlation_score.desc()).limit(limit).all()
    return groups

@router.get("/correlation/groups/{group_id}", response_model=CorrelationGroupOut)
def get_correlation_group(group_id: uuid.UUID, db: Session = Depends(get_db)):
    group = db.query(CorrelationGroup).filter(CorrelationGroup.id == group_id).first()
    if not group:
        raise HTTPException(404, "Grupo de correlación no encontrado")
    return group

@router.post("/correlation/merge")
def merge_correlation_group(
    group_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    incident = consolidate_group_to_incident(group_id, db)
    if not incident:
        raise HTTPException(400, "No se pudo consolidar el grupo en un incidente")
    return {
        "incident_id": str(incident.id),
        "title": incident.title,
        "incident_type": incident.incident_type,
        "severity": incident.severity,
        "source_count": len(incident.related_incident_ids or []),
    }

@router.post("/correlation/split")
def split_correlation_group(
    group_id: uuid.UUID,
    incident_ids: list[str],
    db: Session = Depends(get_db),
):
    group = db.query(CorrelationGroup).filter(CorrelationGroup.id == group_id).first()
    if not group:
        raise HTTPException(404, "Grupo no encontrado")
    current_ids = set(group.incident_ids or [])
    for iid in incident_ids:
        current_ids.discard(iid)
    group.incident_ids = list(current_ids)
    db.commit()
    return {"ok": True, "remaining_incidents": len(current_ids)}

# ─── RESOURCES ─────────────────────────────────────────────────────────

@router.get("/resources/nearby")
def get_nearby_resources(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, ge=1, le=500),
    unit_type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    from math import radians, sin, cos, sqrt, atan2
    query = db.query(OwnUnit).filter(OwnUnit.status == "disponible")
    if unit_type:
        query = query.filter(OwnUnit.unit_type == unit_type)
    units = query.limit(200).all()

    nearby = []
    for u in units:
        if u.lat and u.lng:
            R = 6371
            dlat = radians(u.lat - lat)
            dlon = radians(u.lng - lng)
            a = sin(dlat / 2) ** 2 + cos(radians(lat)) * cos(radians(u.lat)) * sin(dlon / 2) ** 2
            c = 2 * atan2(sqrt(a), sqrt(1 - a))
            dist = R * c
            if dist <= radius_km:
                nearby.append({
                    "id": str(u.id),
                    "name": u.name,
                    "unit_type": u.unit_type,
                    "status": u.status,
                    "lat": u.lat,
                    "lng": u.lng,
                    "distance_km": round(dist, 1),
                    "eta_minutes": u.eta_minutes,
                    "call_sign": u.call_sign,
                    "operator_name": u.operator_name,
                })

    return sorted(nearby, key=lambda x: x["distance_km"])

@router.post("/resources/{resource_id}/assign")
def assign_resource(
    resource_id: uuid.UUID,
    incident_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.query(OwnUnit).filter(OwnUnit.id == resource_id).first()
    if not unit:
        raise HTTPException(404, "Recurso no encontrado")

    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incidente no encontrado")

    unit.status = "asignado"
    unit.assigned_incident_id = incident_id
    unit.last_communication = utcnow()
    db.commit()

    from app.services.websocket_manager import ws_manager
    try:
        ws_manager.broadcast_sync({
            "type": "resource.status_changed",
            "data": {"id": str(unit.id), "status": "asignado", "incident_id": str(incident_id)},
        })
    except Exception:
        pass

    return {"ok": True, "resource_id": str(resource_id), "assigned_to": str(incident_id)}

# ─── TASKS ─────────────────────────────────────────────────────────────

@router.get("/tasks", response_model=list[dict])
def list_tasks(
    incident_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(OperationalTask)
    if incident_id:
        query = query.filter(OperationalTask.incident_id == incident_id)
    if status:
        query = query.filter(OperationalTask.status == status)
    if priority:
        query = query.filter(OperationalTask.priority == priority)
    tasks = query.order_by(OperationalTask.created_at.desc()).limit(limit).all()
    return [
        {
            "id": str(t.id),
            "incident_id": t.incident_id,
            "title": t.title,
            "description": t.description,
            "priority": t.priority,
            "status": t.status,
            "assigned_to": t.assigned_to,
            "created_by": t.created_by,
            "due_at": str(t.due_at) if t.due_at else None,
            "completed_at": str(t.completed_at) if t.completed_at else None,
            "created_at": str(t.created_at) if t.created_at else None,
        }
        for t in tasks
    ]

def _assign_resource(db: Session, assigned_to: str):
    unit = db.query(OwnUnit).filter(
        (OwnUnit.call_sign == assigned_to) | (OwnUnit.name == assigned_to)
    ).first()
    if unit:
        unit.status = "asignado"
        unit.last_communication = utcnow()

def _free_resource(db: Session, assigned_to: str):
    if not assigned_to:
        return
    unit = db.query(OwnUnit).filter(
        (OwnUnit.call_sign == assigned_to) | (OwnUnit.name == assigned_to)
    ).first()
    if unit:
        unit.status = "disponible"
        unit.last_communication = utcnow()

@router.post("/tasks", response_model=dict)
def create_task(
    incident_id: str,
    title: str,
    description: Optional[str] = None,
    priority: str = "media",
    assigned_to: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = OperationalTask(
        id=uuid.uuid4(),
        incident_id=incident_id,
        title=title,
        description=description,
        priority=priority,
        status="pendiente",
        assigned_to=assigned_to,
        created_by=current_user.username,
    )
    db.add(task)

    if assigned_to:
        _assign_resource(db, assigned_to)

    db.commit()

    from app.services.websocket_manager import ws_manager
    try:
        ws_manager.broadcast_sync({
            "type": "task.assigned",
            "data": {"id": str(task.id), "incident_id": incident_id, "title": title},
        })
    except Exception:
        pass

    return {"ok": True, "id": str(task.id)}

@router.patch("/tasks/{task_id}", response_model=dict)
def update_task(
    task_id: uuid.UUID,
    status: Optional[str] = None,
    assigned_to: Optional[str] = None,
    db: Session = Depends(get_db),
):
    task = db.query(OperationalTask).filter(OperationalTask.id == task_id).first()
    if not task:
        raise HTTPException(404, "Tarea no encontrada")
    if status:
        task.status = status
    if assigned_to:
        task.assigned_to = assigned_to
    if status == "cancelada":
        _free_resource(db, task.assigned_to)
    db.commit()
    return {"ok": True, "id": str(task_id)}

@router.post("/tasks/{task_id}/complete", response_model=dict)
def complete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = db.query(OperationalTask).filter(OperationalTask.id == task_id).first()
    if not task:
        raise HTTPException(404, "Tarea no encontrada")
    task.status = "completada"
    task.completed_at = utcnow()
    _free_resource(db, task.assigned_to)
    db.commit()
    return {"ok": True, "id": str(task_id), "completed_by": current_user.username}

# ─── INCIDENT EXTRA ────────────────────────────────────────────────────

@router.get("/incidents/{incident_id}/timeline", response_model=list[IncidentTimelineEntry])
def get_incident_timeline(
    incident_id: uuid.UUID,
    limit: int = Query(100, le=500),
    db: Session = Depends(get_db),
):
    updates = db.query(IncidentUpdate).filter(
        IncidentUpdate.incident_id == incident_id
    ).order_by(IncidentUpdate.created_at.desc()).limit(limit).all()
    return updates

@router.get("/incidents/{incident_id}/sources")
def get_incident_sources(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    sources = db.query(IncidentSource).filter(
        IncidentSource.incident_id == incident_id
    ).order_by(IncidentSource.is_primary.desc(), IncidentSource.created_at.desc()).limit(100).all()
    return sources

@router.get("/incidents/{incident_id}/evidence")
def get_incident_evidence(
    incident_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    evidence = db.query(IncidentEvidence).filter(
        IncidentEvidence.incident_id == incident_id
    ).order_by(IncidentEvidence.created_at.desc()).limit(100).all()
    return evidence

@router.post("/incidents/{incident_id}/assign")
def assign_incident(
    incident_id: uuid.UUID,
    assigned_to: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        raise HTTPException(404, "Incidente no encontrado")
    incident.assigned_to = assigned_to
    incident.status = "assigned" if incident.status in ("nuevo", "en_evaluacion", "under_review") else incident.status
    db.commit()

    update = IncidentUpdate(
        id=uuid.uuid4(),
        incident_id=incident.id,
        action="assigned",
        description=f"Asignado a {assigned_to}",
        operator=current_user.username,
        new_status=incident.status,
    )
    db.add(update)
    db.commit()

    return {"ok": True, "incident_id": str(incident_id), "assigned_to": assigned_to}

# ─── SITREP ────────────────────────────────────────────────────────────
# SITREP endpoints consolidated under /sitrep/reports (see sitrep.py)

# ─── GRAPH ─────────────────────────────────────────────────────────────

@router.get("/graph", response_model=GraphQueryResponse)
def query_graph(
    entity_id: Optional[uuid.UUID] = None,
    incident_id: Optional[uuid.UUID] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    if incident_id:
        data = get_incident_graph(db, incident_id)
    else:
        data = get_entity_graph(db, entity_id, limit=limit)

    return GraphQueryResponse(
        entities=[EntityOut(**e) for e in data["entities"]],
        relationships=[RelationshipEdgeOut(**r) for r in data["relationships"]],
    )

# ─── DECISION LOG ──────────────────────────────────────────────────────

@router.get("/decisions", response_model=list[DecisionLogOut])
def list_decisions(
    incident_id: Optional[uuid.UUID] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(DecisionLog)
    if incident_id:
        query = query.filter(DecisionLog.incident_id == incident_id)
    return query.order_by(DecisionLog.created_at.desc()).limit(limit).all()

@router.post("/decisions", response_model=DecisionLogOut)
def create_decision(
    data: DecisionLogCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.services.cop_service import _broadcast_ws
    log = DecisionLog(
        id=uuid.uuid4(),
        incident_id=data.incident_id,
        decision_type=data.decision_type,
        title=data.title,
        description=data.description,
        operator=current_user.username,
        previous_state=data.previous_state,
        new_state=data.new_state,
        risk_score_before=data.risk_score_before,
        risk_score_after=data.risk_score_after,
        duration_minutes=data.duration_minutes,
        result=data.result,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    _broadcast_ws("decision.created", {"id": str(log.id), "incident_id": str(log.incident_id), "decision_type": log.decision_type})
    return log

# ─── ALERTS ────────────────────────────────────────────────────────────

@router.get("/alerts")
def list_c2_alerts(
    severity: Optional[str] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    from app.models.alert import Alert
    query = db.query(Alert)
    if severity:
        query = query.filter(Alert.severity == severity)
    return query.order_by(Alert.created_at.desc()).limit(limit).all()

@router.post("/alerts/rules")
def create_alert_rule(
    name: str,
    rule_type: str,
    condition: dict,
    severity: str = "medio",
    notify_channels: list[str] = ["websocket"],
    cooldown_minutes: int = 30,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.sitrep import AlertRule
    rule = AlertRule(
        id=uuid.uuid4(),
        name=name,
        rule_type=rule_type,
        condition=condition,
        severity=severity,
        is_active=True,
        notify_channels=notify_channels,
        cooldown_minutes=cooldown_minutes,
        created_by=current_user.username,
    )
    db.add(rule)
    db.commit()
    return {"ok": True, "id": str(rule.id), "name": name}

@router.patch("/alerts/rules/{rule_id}")
def update_alert_rule(
    rule_id: uuid.UUID,
    is_active: Optional[bool] = None,
    severity: Optional[str] = None,
    cooldown_minutes: Optional[int] = None,
    db: Session = Depends(get_db),
):
    from app.models.sitrep import AlertRule
    rule = db.query(AlertRule).filter(AlertRule.id == rule_id).first()
    if not rule:
        raise HTTPException(404, "Regla no encontrada")
    if is_active is not None:
        rule.is_active = is_active
    if severity:
        rule.severity = severity
    if cooldown_minutes:
        rule.cooldown_minutes = cooldown_minutes
    db.commit()
    return {"ok": True, "id": str(rule_id)}

# ─── CAMPAIGNS ─────────────────────────────────────────────────────────

@router.get("/campaigns", response_model=list[CampaignDetectionOut])
def list_campaigns(
    is_reviewed: Optional[bool] = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(CampaignDetectionResult)
    if is_reviewed is not None:
        query = query.filter(CampaignDetectionResult.is_reviewed == is_reviewed)
    rows = query.order_by(CampaignDetectionResult.coordinated_behavior_score.desc()).limit(limit).all()
    return [
        CampaignDetectionOut(
            id=str(r.id),
            campaign_risk=r.campaign_risk,
            coordinated_behavior_score=r.coordinated_behavior_score,
            event_ids=[str(e) for e in (r.event_ids or [])],
            incident_ids=[str(i) for i in (r.incident_ids or [])],
            narrative_cluster=r.narrative_cluster,
            source_count=r.source_count,
            reason=r.reason,
            recommended_action=r.recommended_action,
            is_reviewed=r.is_reviewed,
        )
        for r in rows
    ]

# ─── INGESTION ─────────────────────────────────────────────────────────

@router.get("/ingestion/status")
def get_ingestion_status(db: Session = Depends(get_db)):
    from app.models.raw_item import RawItem
    from app.models.event import Event
    from app.models.alert import Alert
    from app.models.cop import Incident

    now = utcnow()
    hour_ago = now - timedelta(hours=1)

    return {
        "raw_items_total": db.query(RawItem).count(),
        "raw_items_last_hour": db.query(RawItem).filter(RawItem.collected_at >= hour_ago).count(),
        "events_total": db.query(Event).count(),
        "events_last_hour": db.query(Event).filter(Event.created_at >= hour_ago).count(),
        "alerts_total": db.query(Alert).count(),
        "alerts_last_hour": db.query(Alert).filter(Alert.created_at >= hour_ago).count(),
        "incidents_active": db.query(Incident).filter(
            Incident.status.in_(["nuevo", "en_evaluacion", "confirmado"])
        ).count(),
        "updated_at": now.isoformat(),
    }

@router.post("/seed-risk-demo", dependencies=[Depends(require_role("admin"))])
def seed_risk_demo_endpoint(db: Session = Depends(get_db)):
    # Datos de demostración: nunca en producción (PR-02).
    if settings.ENV == "production":
        raise HTTPException(status_code=403, detail="Deshabilitado en producción")
    if not rate_limiter.check("seed-risk-demo", max_requests=3, window_seconds=300):
        raise HTTPException(status_code=429, detail="Demasiadas solicitudes. Espere 5 minutos.")

    from app.services.seed_risk_demo import seed_risk_demo
    result = seed_risk_demo(db)
    return {
        "status": "ok",
        "message": "Datos de demostración de riesgo generados correctamente",
        "data": result,
    }
