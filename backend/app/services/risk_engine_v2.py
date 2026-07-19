import uuid
import hashlib
from datetime import timedelta
from app.utils.time_utils import utcnow
from typing import Optional
from sqlalchemy.orm import Session
from app.models.cop import Incident, RouteImpact, CriticalAsset, OwnUnit
from app.models.event import Event

RISK_ENGINE_VERSION = "2.3.0"

SIGNAL_WEIGHTS = {
    "signal_population_exposure": 0.14,
    "signal_critical_infrastructure": 0.13,
    "signal_route_disruption": 0.16,
    "signal_operational_impact": 0.12,
    "signal_confidence_score": 0.14,
    "signal_duplicate_probability": 0.07,
    "signal_misinformation_risk": 0.06,
    "signal_escalation_probability": 0.10,
    "signal_resource_distance": 0.04,
    "signal_response_time": 0.04,
}

SEVERITY_RANGES = [
    ("critico", 90, 100),
    ("alto", 75, 89),
    ("medio", 50, 74),
    ("bajo", 25, 49),
    ("informativo", 0, 24),
]

def classify_risk(score: float) -> str:
    for level, lo, hi in SEVERITY_RANGES:
        if lo <= score <= hi:
            return level
    return "informativo"

def compute_risk_score(incident: Incident, db: Session, events: Optional[list[Event]] = None, sources: Optional[list] = None) -> dict:
    signals = {}

    sig, reasons, evs = _population_exposure(incident, db)
    signals["signal_population_exposure"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_population_exposure"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _critical_infrastructure(incident, db)
    signals["signal_critical_infrastructure"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_critical_infrastructure"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _route_disruption(incident, db)
    signals["signal_route_disruption"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_route_disruption"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _operational_impact(incident, events)
    signals["signal_operational_impact"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_operational_impact"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _confidence_score(incident, sources)
    signals["signal_confidence_score"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_confidence_score"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _duplicate_probability(incident, events)
    signals["signal_duplicate_probability"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_duplicate_probability"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _misinformation_risk(incident, sources)
    signals["signal_misinformation_risk"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_misinformation_risk"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _escalation_probability(incident, events)
    signals["signal_escalation_probability"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_escalation_probability"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _resource_distance(incident, db)
    signals["signal_resource_distance"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_resource_distance"], "reason": reasons, "evidence": evs}

    sig, reasons, evs = _response_time(incident, db)
    signals["signal_response_time"] = {"score": sig, "weight": SIGNAL_WEIGHTS["signal_response_time"], "reason": reasons, "evidence": evs}

    raw_score = sum(s["score"] * s["weight"] for s in signals.values())
    risk_score = min(100, max(0, round(raw_score)))
    severity = classify_risk(risk_score)
    confidence = min(1.0, signals.get("signal_confidence_score", {}).get("score", 50) / 100)

    risk_summary_parts = []
    if signals["signal_route_disruption"]["score"] > 50:
        risk_summary_parts.append("El incidente afecta una vía crítica.")
    if signals["signal_population_exposure"]["score"] > 50:
        risk_summary_parts.append("Alta exposición poblacional detectada.")
    if signals["signal_critical_infrastructure"]["score"] > 50:
        risk_summary_parts.append("Infraestructura crítica cercana en riesgo.")
    if signals["signal_escalation_probability"]["score"] > 50:
        risk_summary_parts.append("Probabilidad de escalamiento significativa.")
    if signals["signal_confidence_score"]["score"] > 60:
        risk_summary_parts.append("Información confirmada por múltiples fuentes.")
    elif signals["signal_confidence_score"]["score"] < 30:
        risk_summary_parts.append("Baja confianza en las fuentes — requiere verificación.")

    risk_summary = " ".join(risk_summary_parts) if risk_summary_parts else "Evento en evaluación inicial."

    recommendation = _generate_recommendation(incident, signals)

    return {
        "risk_score": risk_score,
        "severity": severity,
        "confidence": round(confidence, 2),
        "risk_summary": risk_summary,
        "recommendation": recommendation,
        "signals": signals,
        "risk_engine_version": RISK_ENGINE_VERSION,
    }

def _population_exposure(incident: Incident, db: Session) -> tuple:
    score = 20
    evidence = []
    reason = "Exposición poblacional base"

    if incident.region:
        high_pop = {"lima": 40, "callao": 35, "arequipa": 25, "trujillo": 20}
        for k, v in high_pop.items():
            if k in incident.region.lower():
                score += v
                reason = f"Alta densidad poblacional en {incident.region}"
                evidence.append(f"Región: {incident.region}")
                break

    critical_nearby = db.query(CriticalAsset).filter(
        CriticalAsset.asset_type.in_(["hospital", "colegio", "mercado"])
    ).count()
    if critical_nearby > 0:
        score += 15
        reason += " con infraestructura social cercana"
        evidence.append(f"{critical_nearby} activos sociales cercanos")

    return min(score, 100), reason, evidence

def _critical_infrastructure(incident: Incident, db: Session) -> tuple:
    score = 15
    evidence = []
    reason = "Sin infraestructura crítica detectada"

    infra_types = ["hospital", "base_militar", "comisaria", "aeropuerto",
                   "puerto", "central_electrica", "puente", "antena_comunicacion"]
    found = []
    for it in infra_types:
        count = db.query(CriticalAsset).filter(
            CriticalAsset.asset_type == it
        ).count()
        if count > 0:
            found.append(it)
            score += 12

    if found:
        reason = f"Infraestructura crítica cercana: {', '.join(found)}"
        evidence = [f"{t}: presente en la zona" for t in found]

    return min(score, 100), reason, evidence

def _route_disruption(incident: Incident, db: Session) -> tuple:
    score = 15
    evidence = []
    reason = "Sin afectación vial detectada"

    routes = db.query(RouteImpact).filter(
        RouteImpact.incident_id == incident.id
    ).all()

    if routes:
        for r in routes:
            if r.impact_level == "alto":
                score += 30
                evidence.append(f"Ruta {r.route_name}: impacto alto")
            elif r.impact_level == "medio":
                score += 20
                evidence.append(f"Ruta {r.route_name}: impacto medio")
            else:
                score += 10
                evidence.append(f"Ruta {r.route_name}: impacto {r.impact_level}")

        route_names = [r.route_name for r in routes]
        reason = f"El incidente afecta rutas críticas: {', '.join(route_names)}"

    if incident.affected_route:
        score += 25
        evidence.append(f"Ruta afectada: {incident.affected_route}")

    route_keywords = ["panamericana", "carretera", "via", "ruta", "autopista", "km"]
    text = f"{incident.title or ''} {incident.description or ''} {incident.location_text or ''}".lower()
    matches = [kw for kw in route_keywords if kw in text]
    if matches:
        score += 15
        evidence.append(f"Menciones viales: {', '.join(matches)}")

    if incident.lat and incident.lng:
        route_count = db.query(RouteImpact).count()
        if route_count > 0:
            score += 10
            evidence.append("Ubicación en zona con rutas registradas")

    return min(score, 100), reason, evidence

def _operational_impact(incident: Incident, events: Optional[list[Event]] = None) -> tuple:
    score = 20
    evidence = []
    reason = "Impacto operacional en evaluación"

    if incident.severity in ("critico", "alto"):
        score += 25
        evidence.append(f"Severidad del incidente: {incident.severity}")

    if events:
        for e in events:
            if getattr(e, "risk_score", 0) and e.risk_score > 0.7:
                score += 10
                evidence.append(f"Evento relacionado con riesgo alto: {e.title}")

    if incident.risk_score > 70:
        score += 15
        evidence.append(f"Risk score elevado: {incident.risk_score}")

    if incident.confidence > 0.7:
        score += 10
        evidence.append(f"Alta confianza: {incident.confidence:.0%}")

    return min(score, 100), reason, evidence

def _confidence_score(incident: Incident, sources: Optional[list] = None) -> tuple:
    score = 25
    evidence = []
    reason = "Confianza en evaluación"

    source_count = 0
    if sources:
        source_count = len(sources)
        evidence.append(f"{source_count} fuentes registradas")
    else:
        pass

    if source_count >= 3:
        score += 25
        reason = "El evento fue confirmado por múltiples fuentes"
        evidence.append(f"{source_count} fuentes confirman el evento")
    elif source_count >= 2:
        score += 15
        reason = "Confirmado por al menos 2 fuentes"
    elif source_count == 1:
        score += 5
        reason = "Reportado por una sola fuente"

    if incident.confidence > 0:
        score += int(incident.confidence * 20)
        evidence.append(f"Confianza del sistema: {incident.confidence:.0%}")

    if incident.lat and incident.lng:
        score += 10
        evidence.append("Georreferenciación precisa disponible")

    if getattr(incident, "confirmed_at", None):
        score += 15
        evidence.append("Confirmado oficialmente")

    return min(score, 100), reason, evidence

def _duplicate_probability(incident: Incident, events: Optional[list[Event]] = None) -> tuple:
    score = 5
    evidence = []
    reason = "Baja probabilidad de duplicado"

    text_hash_input = f"{incident.title or ''}{incident.description or ''}{incident.location_text or ''}"
    hashlib.sha256(text_hash_input.encode()).hexdigest()

    if events:
        similar_count = sum(1 for e in events if getattr(e, "embedding", None) is not None)
        if similar_count > 3:
            score = 30
            reason = "Múltiples eventos similares detectados"
            evidence.append(f"{similar_count} eventos con embeddings similares")

    if incident.source_url:
        hashlib.sha256(incident.source_url.encode()).hexdigest()
        score += 5
        evidence.append(f"URL registrada: {incident.source_url[:50]}...")

    if getattr(incident, "related_incident_ids", None) and len(incident.related_incident_ids) > 0:
        score += 15
        reason = "Relacionado con otros incidentes existentes"
        evidence.append(f"{len(incident.related_incident_ids)} incidentes relacionados")

    return min(score, 100), reason, evidence

def _misinformation_risk(incident: Incident, sources: Optional[list] = None) -> tuple:
    score = 10
    evidence = []
    reason = "Bajo riesgo de desinformación"

    if not incident.lat or not incident.lng:
        score += 20
        evidence.append("Sin georreferenciación precisa")

    if not incident.source_name:
        score += 15
        evidence.append("Fuente no identificada")

    if sources:
        low_rep = sum(1 for s in sources if getattr(s, "confidence", 0.5) < 0.3)
        if low_rep > 0:
            score += low_rep * 15
            evidence.append(f"{low_rep} fuentes con baja reputación")

    text = f"{incident.title or ''} {incident.description or ''}".lower()
    rumor_keywords = ["supuesto", "presunto", "versión", "rumor", "circular", "se dice", "informacion no confirmada"]
    matches = [kw for kw in rumor_keywords if kw in text]
    if matches:
        score += 20
        reason = "Texto contiene marcadores de posible desinformación"
        evidence.append(f"Términos detectados: {', '.join(matches)}")

    return min(score, 100), reason, evidence

def _escalation_probability(incident: Incident, events: Optional[list[Event]] = None) -> tuple:
    score = 15
    evidence = []
    reason = "Baja probabilidad de escalamiento"

    escalation_types = ["protesta", "bloqueo", "disturbio", "paro", "marcha", "concentracion", "toma"]
    text = f"{incident.title or ''} {incident.description or ''}".lower()
    matches = [t for t in escalation_types if t in text]
    if matches:
        score += 30
        reason = "Tipo de evento con alto potencial de escalamiento"
        evidence.append(f"Tipo escalable: {', '.join(matches)}")

    if incident.severity == "critico":
        score += 20
        evidence.append("Severidad crítica — alto potencial de escalamiento")

    if events:
        recent = [e for e in events if e.created_at and e.created_at >= utcnow() - timedelta(hours=1)]
        if len(recent) > 5:
            score += 20
            reason = "Alta frecuencia de reportes recientes"
            evidence.append(f"{len(recent)} reportes en la última hora")

    return min(score, 100), reason, evidence

def _resource_distance(incident: Incident, db: Session) -> tuple:
    score = 50
    evidence = []
    reason = "Distancia a recursos no determinada"

    nearby_units = db.query(OwnUnit).filter(
        OwnUnit.status == "disponible"
    ).count()

    if nearby_units > 0:
        score = 60 + min(nearby_units * 5, 30)
        reason = "Recursos disponibles cercanos"
        evidence.append(f"{nearby_units} unidades disponibles")
    else:
        score = 20
        reason = "Sin recursos disponibles cercanos"
        evidence.append("0 unidades disponibles")

    return min(score, 100), reason, evidence

def _response_time(incident: Incident, db: Session) -> tuple:
    score = 40
    evidence = []
    reason = "Tiempo de respuesta estimado no disponible"

    nearby = db.query(OwnUnit).filter(
        OwnUnit.status == "disponible"
    ).first()

    if nearby and nearby.eta_minutes:
        eta = nearby.eta_minutes
        if eta < 10:
            score = 85
            reason = "Respuesta rápida posible (menos de 10 min)"
        elif eta < 30:
            score = 65
            reason = f"Respuesta estimada en {eta} min"
        else:
            score = 40
            reason = f"Respuesta lejana ({eta} min)"
        evidence.append(f"ETA: {eta} min")

    return min(score, 100), reason, evidence

def _generate_recommendation(incident: Incident, signals: dict) -> str:
    recs = []

    if signals.get("signal_route_disruption", {}).get("score", 0) > 50:
        recs.append("Validar con SUTRAN estado de la vía y evaluar rutas alternas.")

    if signals.get("signal_critical_infrastructure", {}).get("score", 0) > 50:
        recs.append("Verificar estado de infraestructura crítica cercana.")

    if signals.get("signal_escalation_probability", {}).get("score", 0) > 60:
        recs.append("Monitorear concentración social y escalamiento del evento.")

    if signals.get("signal_population_exposure", {}).get("score", 0) > 50:
        recs.append("Evaluar necesidad de evacuación o alerta a la población.")

    if signals.get("signal_confidence_score", {}).get("score", 0) < 30:
        recs.append("Verificar con fuente oficial antes de activar protocolos.")

    if signals.get("signal_misinformation_risk", {}).get("score", 0) > 50:
        recs.append("Corroborar información con múltiples fuentes independientes.")

    if signals.get("signal_operational_impact", {}).get("score", 0) > 60:
        recs.append("Activar centro de operaciones de emergencia.")

    recs.append("Mantener monitoreo continuo y actualizar SITREP.")

    return " ".join(recs[:3])

def evaluate_incident(incident_id: uuid.UUID, db: Session) -> dict:
    from app.models.cop import Incident as IncidentModel, IncidentSource as IncidentSourceModel
    incident = db.query(IncidentModel).filter(IncidentModel.id == incident_id).first()
    if not incident:
        raise ValueError("Incidente no encontrado")

    sources = db.query(IncidentSourceModel).filter(
        IncidentSourceModel.incident_id == incident_id
    ).all()

    events = None
    if incident.related_incident_ids:
        from app.models.event import Event as EventModel
        events = db.query(EventModel).filter(
            EventModel.id.in_(incident.related_incident_ids)
        ).all()

    result = compute_risk_score(incident, db, events, sources)

    return result
