from typing import Optional

from app.services.risk_engine.signals import (
    mentions_signal, type_signal, source_diversity_signal, location_presence_signal,
    velocity_signal, spike_signal, sentiment_signal, geo_risk_signal,
    temporal_signal, entity_network_signal, source_reputation_signal,
    population_exposure_signal, critical_infrastructure_signal,
    route_disruption_signal, operational_impact_signal, confidence_score_signal,
    duplicate_probability_signal, misinformation_risk_signal,
    escalation_probability_signal, resource_distance_signal, response_time_signal,
)
from app.services.risk_engine.aggregator import aggregate_v1, aggregate_operational
from app.models.alert import Alert
from app.services.websocket_manager import ws_manager

ALERT_LEVELS = ["informativo", "bajo", "medio", "alto", "critico"]


def level_ge(level: str, min_level: str) -> bool:
    """True si ``level`` es igual o más grave que ``min_level``."""
    try:
        return ALERT_LEVELS.index(level) >= ALERT_LEVELS.index(min_level)
    except ValueError:
        return True

TYPE_SCORE = {
    "security": 0.85, "natural_disaster": 0.90, "social_event": 0.70,
    "organizational_event": 0.40, "general": 0.20,
    "bloqueo_vial": 0.85, "sismo": 0.90, "incendio": 0.88, "inundacion": 0.85,
    "accidente_transito": 0.70, "protesta": 0.75, "criminalidad": 0.80,
    "huaico": 0.85, "accidente_aereo": 0.95,
}


def get_first_seen(event):
    return getattr(event, "first_detected_at", event.created_at)


def calculate_risk(event, nlp_data: dict = None, sources: list = None,
                   similar_count: int = 0, nearest_unit_km: Optional[float] = None,
                   response_minutes: Optional[float] = None) -> dict:

    signals = {
        "mentions": mentions_signal(event),
        "type": type_signal(event, TYPE_SCORE),
        "velocity": velocity_signal(event, get_first_seen),
        "spike": spike_signal(event),
        "geo_risk": geo_risk_signal(event),
        "temporal": temporal_signal(event),
        "source": source_diversity_signal(event),
        "source_rep": source_reputation_signal(sources or []),
        "population_exposure": population_exposure_signal(event),
        "critical_infrastructure": critical_infrastructure_signal(event),
        "route_disruption": route_disruption_signal(event),
        "operational_impact": operational_impact_signal(event),
        "confidence_score": confidence_score_signal(event, sources),
        "duplicate_probability": duplicate_probability_signal(event, similar_count),
        "misinformation_risk": misinformation_risk_signal(event, sources),
        "escalation_probability": escalation_probability_signal(event),
        "resource_distance": resource_distance_signal(event, nearest_unit_km),
        "response_time": response_time_signal(event, response_minutes),
    }

    if nlp_data:
        signals["sentiment"] = sentiment_signal(nlp_data)
        signals["entity_network"] = entity_network_signal(nlp_data)
        signals["location"] = location_presence_signal(event)
    else:
        signals["sentiment"] = 0.5
        signals["entity_network"] = 0.2
        signals["location"] = location_presence_signal(event)

    signals["escalation_probability"] = escalation_probability_signal(event)

    score_v1 = aggregate_v1(signals)
    score_op, components = aggregate_operational(signals)

    return {
        "score_v1": score_v1,
        "score_operational": score_op,
        "score": score_op,
        "components": components,
        "signals": signals,
    }


def build_alert_message(event, risk_result: dict) -> str:
    comp = risk_result.get("components", {})
    signals = risk_result.get("signals", {})
    parts = []

    event_type_label = event.type.replace("_", " ").title() if event.type else "Evento"
    location = event.location or "ubicación no especificada"

    parts.append(f"{event_type_label} detectado en {location}.")

    if comp.get("threat", 0) > 0.6:
        parts.append(f"Amenaza: {comp['threat']:.0%}.")
    if comp.get("vulnerability", 0) > 0.5:
        parts.append("Afecta zona vulnerable.")
    if comp.get("exposure", 0) > 0.5:
        parts.append("Alta exposición poblacional.")
    if comp.get("velocity", 0) > 0.6:
        parts.append("Evento en escalamiento rápido.")
    if comp.get("confidence", 0) > 0.6:
        sources_count = event.source_diversity or 1
        parts.append(f"Confirmado por {sources_count} fuente(s).")
    if comp.get("confidence", 0) < 0.3:
        parts.append("Baja confianza — requiere verificación.")

    if signals.get("route_disruption", 0) > 0.5:
        parts.append("Impacto en vías de transporte.")
    if signals.get("critical_infrastructure", 0) > 0.5:
        parts.append("Cercano a infraestructura crítica.")
    if signals.get("escalation_probability", 0) > 0.6:
        parts.append(f"Probabilidad de escalamiento: {signals['escalation_probability']:.0%}.")
    if signals.get("misinformation_risk", 0) > 0.6:
        parts.append("Posible desinformación — verificar fuentes.")

    if signals.get("resource_distance", 0) < 0.3:
        parts.append("Unidades distantes del evento.")
    if signals.get("response_time", 0) > 0.7:
        parts.append("Respuesta rápida posible.")

    return " ".join(parts)


def classify_risk(score: float) -> str:
    if score < 0.3:
        return "bajo"
    elif score < 0.6:
        return "medio"
    elif score < 0.8:
        return "alto"
    return "critico"


def generate_alert_if_needed(db, event, nlp_data=None, sources=None,
                              similar_count=0, nearest_unit_km=None,
                              response_minutes=None):
    risk_result = calculate_risk(event, nlp_data, sources, similar_count,
                                 nearest_unit_km, response_minutes)
    return maybe_generate_alert(
        db, event, risk_result=risk_result,
        min_level="informativo", dedupe=False,
    )


def maybe_generate_alert(db, event, risk_result=None, min_level="informativo",
                         dedupe=False):
    """Crea la alerta de un evento respetando umbral y deduplicación.

    - ``risk_result``: resultado de ``calculate_risk``; si no se pasa, se
      recalcula.
    - ``min_level``: nivel mínimo (informativo|bajo|medio|alto|critico).
      ``informativo`` reproduce el comportamiento original (alertar todo).
    - ``dedupe``: si True, no crea una alerta si ya existe una con el mismo
      ``event_id`` y severidad (idempotencia del pipeline).
    Devuelve la Alert creada o ``None`` si se omitió.
    """
    if risk_result is None:
        risk_result = calculate_risk(event)

    score = risk_result["score"]
    level = classify_risk(score)

    event.risk_score = score
    event.risk_level = level

    if not level_ge(level, min_level):
        return None

    if dedupe:
        existing = db.query(Alert).filter(
            Alert.event_id == event.id,
            Alert.severity == level,
            Alert.deleted_at.is_(None),
        ).first()
        if existing is not None:
            return None

    message = build_alert_message(event, risk_result)

    alert = Alert(
        event_id=event.id,
        severity=level,
        risk_score=score,
        message=message,
    )
    db.add(alert)
    db.flush()

    ws_manager.broadcast_sync({
        "type": "new_alert",
        "event_id": event.id,
        "severity": level,
        "title": event.title or "Alerta",
        "message": message,
        "score": score,
        "components": risk_result.get("components"),
    })

    return alert
