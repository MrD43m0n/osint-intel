import logging

from app.utils.time_utils import utcnow
from sqlalchemy.orm import Session

from app.models.sitrep import SituationReport
from app.models.event import Event
from app.models.cop import Incident
from app.services.risk_engine.engine import classify_risk

logger = logging.getLogger(__name__)

def generate_sitrep(db: Session, incident_id: str = None,
                    event_ids: list[str] = None,
                    scope: str = "general",
                    operator_id: str = None) -> SituationReport:

    events = []
    incident = None

    if incident_id:
        incident = db.query(Incident).filter(Incident.id == incident_id).first()

    if event_ids:
        events = db.query(Event).filter(Event.id.in_(event_ids)).all()
    elif incident:
        related = getattr(incident, "related_incident_ids", []) or []
        events = db.query(Event).filter(Event.id.in_(related)).all()
    else:
        events = db.query(Event).order_by(Event.created_at.desc()).limit(20).all()

    risk_scores = [getattr(e, "risk_score", 0) or 0 for e in events]
    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
    max_risk = max(risk_scores) if risk_scores else 0

    event_types = {}
    locations = set()
    high_risk_events = 0
    for e in events:
        if e.type:
            event_types[e.type] = event_types.get(e.type, 0) + 1
        if e.location:
            locations.add(e.location)
        if (e.risk_score or 0) >= 0.7:
            high_risk_events += 1

    sorted_events = sorted(events, key=lambda e: e.risk_score or 0, reverse=True)

    sitrep_data = {
        "generated_at": utcnow().isoformat(),
        "scope": scope,
        "period": {
            "start": min((e.created_at for e in events if e.created_at), default=utcnow()).isoformat(),
            "end": max((e.created_at for e in events if e.created_at), default=utcnow()).isoformat(),
        },
        "summary": {
            "total_events": len(events),
            "avg_risk_score": round(avg_risk, 3),
            "max_risk_score": round(max_risk, 3),
            "risk_level": classify_risk(avg_risk),
            "high_risk_events": high_risk_events,
            "unique_locations": len(locations),
            "event_type_breakdown": event_types,
            "locations": list(locations)[:50],
        },
        "top_events": [
            {
                "id": str(e.id),
                "title": e.title,
                "type": e.type,
                "location": e.location,
                "risk_score": getattr(e, "risk_score", 0) or 0,
                "risk_level": getattr(e, "risk_level", classify_risk(e.risk_score or 0)),
                "created_at": e.created_at.isoformat() if e.created_at else None,
                "lat": e.lat, "lng": e.lng,
            }
            for e in sorted_events[:10]
        ],
        "risk_distribution": {
            "critico": sum(1 for s in risk_scores if s >= 0.8),
            "alto": sum(1 for s in risk_scores if 0.6 <= s < 0.8),
            "medio": sum(1 for s in risk_scores if 0.3 <= s < 0.6),
            "bajo": sum(1 for s in risk_scores if s < 0.3),
        },
    }

    if incident:
        sitrep_data["incident"] = {
            "id": str(incident.id),
            "title": incident.title,
            "type": incident.incident_type,
            "status": incident.status,
            "severity": incident.severity,
            "confidence": getattr(incident, "confidence", 0.5) or 0.5,
            "location": incident.location_text,
            "lat": incident.lat,
            "lng": incident.lng,
        }

    report_id = generate_report_id()
    report = SituationReport(
        id=report_id,
        title=f"SITREP {scope.upper()} - {utcnow().strftime('%Y-%m-%d %H:%M')}",
        report_type=scope,
        generated_by=operator_id or "system",
        incident_id=incident_id,
        event_ids=[str(e.id) for e in events],
        data_json=sitrep_data,
        summary=sitrep_data.get("summary", {}).get("risk_level", "unknown"),
        risk_level=sitrep_data.get("summary", {}).get("risk_level", "unknown"),
        avg_risk_score=avg_risk,
        max_risk_score=max_risk,
        total_events=len(events),
        is_published=True,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report

def generate_report_id() -> str:
    now = utcnow()
    return f"SITREP-{now.strftime('%Y%m%d-%H%M%S')}-{now.microsecond % 1000:03d}"

def get_sitrep_text(report: SituationReport) -> str:
    data = report.data_json or {}
    summary = data.get("summary", {})
    lines = [
        "INFORME DE SITUACIÓN (SITREP)",
        f"ID: {report.id}",
        f"Tipo: {report.report_type}",
        f"Generado: {report.generated_at or report.created_at}",
        "",
        "=== RESUMEN ===",
        f"Total de eventos: {summary.get('total_events', 0)}",
        f"Nivel de riesgo promedio: {summary.get('risk_level', 'unknown').upper()}",
        f"Puntaje máximo: {summary.get('max_risk_score', 0)}",
        f"Eventos de alto riesgo: {summary.get('high_risk_events', 0)}",
        f"Ubicaciones afectadas: {summary.get('unique_locations', 0)}",
        "",
        "=== DISTRIBUCIÓN DE RIESGO ===",
    ]
    dist = summary.get("risk_distribution", {})
    for level, count in dist.items():
        lines.append(f"  {level.capitalize()}: {count}")

    if data.get("incident"):
        inc = data["incident"]
        lines.append("")
        lines.append("=== INCIDENTE ASOCIADO ===")
        lines.append(f"  {inc.get('title', 'N/A')}")
        lines.append(f"  Tipo: {inc.get('type', 'N/A')}")
        lines.append(f"  Estado: {inc.get('status', 'N/A')}")
        lines.append(f"  Severidad: {inc.get('severity', 'N/A')}")

    lines.append("")
    lines.append("=== TOP 5 EVENTOS ===")
    for ev in data.get("top_events", [])[:5]:
        lines.append(f"  [{ev.get('risk_level', '?')}] {ev.get('title', 'N/A')}")
        lines.append(f"    Tipo: {ev.get('type', 'N/A')} | Ubicación: {ev.get('location', 'N/A')}")
        lines.append(f"    Riesgo: {ev.get('risk_score', 0)}")

    return "\n".join(lines)
