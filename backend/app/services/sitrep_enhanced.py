import logging
from app.utils.time_utils import utcnow
from typing import Optional
from sqlalchemy.orm import Session

from app.models.cop import Incident, RouteImpact
from app.models.sitrep import SituationReport

logger = logging.getLogger(__name__)

def generate_report_id() -> str:
    now = utcnow()
    return f"SITREP-{now.strftime('%Y%m%d-%H%M%S')}-{now.microsecond % 1000:03d}"

def generate_sitrep_text(
    db: Session,
    scope: str = "general",
    incident_id: Optional[str] = None,
    region: Optional[str] = None,
    threat_type: Optional[str] = None,
    operator_id: Optional[str] = None,
) -> SituationReport:

    incidents_query = db.query(Incident)

    if incident_id:
        try:
            import uuid
            incidents_query = incidents_query.filter(Incident.id == uuid.UUID(incident_id))
        except Exception:
            pass
    else:
        active_statuses = ["nuevo", "en_evaluacion", "confirmado", "monitoring", "assigned"]
        if scope == "criticos":
            incidents_query = incidents_query.filter(
                Incident.severity.in_(["critico", "alto"]),
                Incident.status.in_(active_statuses),
            )
        elif scope == "region" and region:
            incidents_query = incidents_query.filter(
                Incident.region == region,
                Incident.status.in_(active_statuses),
            )
        elif scope == "threat" and threat_type:
            incidents_query = incidents_query.filter(
                Incident.incident_type == threat_type,
                Incident.status.in_(active_statuses),
            )
        else:
            incidents_query = incidents_query.filter(
                Incident.status.in_(active_statuses),
            )

    incidents = incidents_query.order_by(
        Incident.severity.desc(),
        Incident.risk_score.desc(),
    ).all()

    critical = [i for i in incidents if i.severity == "critico"]
    high = [i for i in incidents if i.severity == "alto"]
    medium = [i for i in incidents if i.severity == "medio"]
    low = [i for i in incidents if i.severity in ("bajo", "informativo")]

    risk_scores = [i.risk_score or 0 for i in incidents]
    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0
    max_risk = max(risk_scores) if risk_scores else 0

    route_impacts = db.query(RouteImpact).filter(
        RouteImpact.impact_level.in_(["alto", "medio"])
    ).all()

    routes_by_incident = {}
    for ri in route_impacts:
        routes_by_incident.setdefault(str(ri.incident_id), []).append(ri)

    regions = {}
    for i in incidents:
        if i.region:
            regions[i.region] = regions.get(i.region, 0) + 1

    types = {}
    for i in incidents:
        types[i.incident_type] = types.get(i.incident_type, 0) + 1

    now = utcnow()
    date_str = now.strftime("%d/%m/%Y - %H:%M UTC")

    text_parts = [
        f"SITREP {date_str}",
        "=" * 50,
        "",
    ]

    if scope == "criticos":
        text_parts.append("REPORTE DE INCIDENTES CRÍTICOS")
    elif scope == "region":
        text_parts.append(f"REPORTE POR REGIÓN: {region}")
    elif scope == "threat":
        text_parts.append(f"REPORTE POR TIPO DE AMENAZA: {threat_type}")
    else:
        text_parts.append("REPORTE DE SITUACIÓN GENERAL")
    text_parts.append("")

    text_parts.append("1. RESUMEN EJECUTIVO")
    text_parts.append(f"   • Total incidentes activos: {len(incidents)}")
    text_parts.append(f"   • Críticos: {len(critical)} | Altos: {len(high)} | Medios: {len(medium)} | Bajos: {len(low)}")
    text_parts.append(f"   • Riesgo promedio: {avg_risk:.1f} | Riesgo máximo: {max_risk:.1f}")
    text_parts.append(f"   • Rutas afectadas: {len(route_impacts)}")
    text_parts.append(f"   • Regiones afectadas: {len(regions)}")
    text_parts.append("")

    if critical:
        text_parts.append("2. EVENTOS CRÍTICOS")
        for i in critical[:5]:
            text_parts.append(f"   • [{i.incident_type.upper()}] {i.title}")
            if i.location_text:
                text_parts.append(f"     Ubicación: {i.location_text}")
            if i.region:
                text_parts.append(f"     Región: {i.region}")
            risk_pct = i.risk_score if i.risk_score else 0
            text_parts.append(f"     Riesgo: {risk_pct:.0f}/100 | Confianza: {int((i.confidence or 0) * 100)}%")
            if str(i.id) in routes_by_incident:
                for r in routes_by_incident[str(i.id)]:
                    text_parts.append(f"     Ruta afectada: {r.route_name} ({r.impact_level})")
            text_parts.append("")

    if high:
        text_parts.append("3. EVENTOS DE ALTO RIESGO")
        for i in high[:5]:
            text_parts.append(f"   • [{i.incident_type.upper()}] {i.title} — {i.location_text or ''}")
        text_parts.append("")

    if route_impacts:
        text_parts.append("4. IMPACTO EN RUTAS")
        for ri in route_impacts[:10]:
            text_parts.append(f"   • {ri.route_name}: {ri.impact_level} — {ri.description or ''}")
        text_parts.append("")

    text_parts.append("5. DISTRIBUCIÓN GEOGRÁFICA")
    for reg, cnt in sorted(regions.items(), key=lambda x: x[1], reverse=True)[:10]:
        text_parts.append(f"   • {reg}: {cnt} incidente(s)")
    text_parts.append("")

    text_parts.append("6. DISTRIBUCIÓN POR TIPO")
    for t, cnt in sorted(types.items(), key=lambda x: x[1], reverse=True):
        text_parts.append(f"   • {t}: {cnt}")
    text_parts.append("")

    text_parts.append("7. RECOMENDACIONES")
    if critical:
        text_parts.append(f"   • Priorizar atención a los {len(critical)} incidentes críticos.")
    if route_impacts:
        text_parts.append("   • Evaluar rutas alternas para mitigar impacto logístico.")
    text_parts.append("   • Mantener monitoreo continuo vía WebSocket.")
    text_parts.append("   • Actualizar SITREP cada hora o ante cambios significativos.")
    text_parts.append("")

    text_parts.append("— Fin del reporte —")

    report_text = "\n".join(text_parts)

    sitrep_data = {
        "generated_at": now.isoformat(),
        "scope": scope,
        "region": region,
        "threat_type": threat_type,
        "total_incidents": len(incidents),
        "critical_count": len(critical),
        "high_count": len(high),
        "medium_count": len(medium),
        "low_count": len(low),
        "avg_risk_score": round(avg_risk, 1),
        "max_risk_score": round(max_risk, 1),
        "route_impacts_count": len(route_impacts),
        "regions_affected": len(regions),
        "region_breakdown": regions,
        "type_breakdown": types,
        "critical_incidents": [
            {"id": str(i.id), "title": i.title, "type": i.incident_type,
             "location": i.location_text, "risk_score": i.risk_score,
             "region": i.region} for i in critical[:10]
        ],
        "high_incidents": [
            {"id": str(i.id), "title": i.title, "location": i.location_text,
             "risk_score": i.risk_score} for i in high[:10]
        ],
        "route_impacts": [
            {"route": ri.route_name, "impact": ri.impact_level,
             "description": ri.description} for ri in route_impacts[:20]
        ],
    }

    report_id = generate_report_id()
    report = SituationReport(
        id=report_id,
        title=f"SITREP {scope.upper()} - {now.strftime('%Y-%m-%d %H:%M')}",
        report_type=scope,
        generated_by=operator_id or "system",
        incident_id=incident_id,
        data_json=sitrep_data,
        summary=report_text,
        risk_level="critico" if critical else ("alto" if high else "medio" if medium else "bajo"),
        avg_risk_score=round(avg_risk, 1),
        max_risk_score=round(max_risk, 1),
        total_events=len(incidents),
        is_published=True,
        published_at=now,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report

def generate_pdf_text(report: SituationReport) -> str:
    return report.summary or "SIN CONTENIDO"

def get_sitrep_text(report: SituationReport) -> str:
    return report.summary or "SIN CONTENIDO"
