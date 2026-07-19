from app.models.event import Event
from app.utils.time_utils import utcnow
from typing import Optional

def mentions_signal(event: Event) -> float:
    return min(event.mentions_count / 10, 1.0)

def type_signal(event: Event, type_score_map: dict) -> float:
    return type_score_map.get(event.type, 0.3)

def source_diversity_signal(event: Event) -> float:
    return min(event.source_diversity / 5, 1.0)

def location_presence_signal(event: Event) -> float:
    return 0.7 if event.location else 0.3

def velocity_signal(event: Event, get_first_seen) -> float:
    hours = max((utcnow() - get_first_seen(event)).total_seconds() / 3600, 1)
    return min(event.mentions_count / hours, 1.0)

def spike_signal(event: Event) -> float:
    return getattr(event, "spike_score", 0.0) or 0.0

GEO_RISK_MAP = {
    "lima": 0.8, "callao": 0.7, "piura": 0.4, "cusco": 0.3, "arequipa": 0.5,
    "trujillo": 0.4, "chiclayo": 0.4, "ica": 0.3, "huancayo": 0.4, "puno": 0.3,
    "ayacucho": 0.3, "tacna": 0.3, "iquitos": 0.3, "pucallpa": 0.3, "chimbote": 0.3,
    "villa el salvador": 0.8, "san juan de miraflores": 0.8, "ate": 0.8, "comas": 0.8,
}

def geo_risk_signal(event: Event) -> float:
    if not event.location:
        return 0.3
    loc = event.location.lower().strip()
    for kw, risk in GEO_RISK_MAP.items():
        if kw == loc or kw in loc:
            return risk
    if "lima" in loc:
        return 0.8
    return 0.4

def sentiment_signal(nlp_data: dict) -> float:
    keywords = nlp_data.get("keywords", [])
    text = nlp_data.get("summary", "")
    neg_words = [
        "violencia", "muerte", "herido", "crimen", "ataque", "disturbio",
        "explosion", "secuestro", "crisis", "emergencia", "desastre",
        "asesinato", "masacre", "bomba", "incendio", "saqueo",
    ]
    pos_words = [
        "acuerdo", "paz", "progreso", "ayuda", "rescate", "solucion",
        "estable", "calma", "mejora", "rehabilitacion",
    ]
    score = 0.0
    combined = (text.lower() + " " + " ".join(keywords).lower())
    for w in neg_words:
        if w in combined:
            score += 0.05
    for w in pos_words:
        if w in combined:
            score -= 0.03
    return max(0.0, min(0.5 + score, 1.0))

SOURCE_REPUTATION = {
    "oficial": 0.9, "verified": 0.8, "media": 0.7, "rss": 0.6,
    "social": 0.4, "blog": 0.3, "forum": 0.2, "unknown": 0.5,
}

def source_reputation_signal(sources: list[str]) -> float:
    if not sources:
        return 0.5
    scores = [SOURCE_REPUTATION.get("unknown", 0.5)]
    for s in sources:
        sl = s.lower()
        for key, val in SOURCE_REPUTATION.items():
            if key in sl:
                scores.append(val)
                break
    return sum(scores) / len(scores)

TEMPORAL_WEIGHTS = {
    0: 0.7, 1: 0.7, 2: 0.8, 3: 0.8, 4: 0.8, 5: 0.7,
    6: 0.5, 7: 0.4, 8: 0.3, 9: 0.3, 10: 0.3, 11: 0.3,
    12: 0.3, 13: 0.3, 14: 0.3, 15: 0.3, 16: 0.4, 17: 0.4,
    18: 0.5, 19: 0.6, 20: 0.6, 21: 0.7, 22: 0.7, 23: 0.7,
}

def temporal_signal(event: Event) -> float:
    dt = event.last_updated_at or event.created_at
    if not dt:
        return 0.5
    hour = dt.hour if hasattr(dt, "hour") else 12
    return TEMPORAL_WEIGHTS.get(hour, 0.5)

def entity_network_signal(nlp_data: dict) -> float:
    entities = nlp_data.get("entities", {})
    person = len(entities.get("PERSON", []))
    org = len(entities.get("ORG", []))
    gpe = len(entities.get("GPE", []))
    total = person + org + gpe
    if total == 0:
        return 0.2
    return min(person * 0.1 + org * 0.15 + gpe * 0.1, 1.0)

def population_exposure_signal(event: Event) -> float:
    """Señal de exposición poblacional basada en ubicación."""
    high_population_zones = {
        "lima": 0.9, "callao": 0.85, "arequipa": 0.7, "trujillo": 0.65,
        "chiclayo": 0.6, "piura": 0.6, "cusco": 0.55, "huancayo": 0.5,
        "iquitos": 0.5, "pucallpa": 0.45, "chimbote": 0.45,
    }
    if not event.location:
        return 0.3
    loc = event.location.lower().strip()
    for kw, risk in high_population_zones.items():
        if kw in loc:
            return risk
    return 0.3

def critical_infrastructure_signal(event: Event) -> float:
    """Detecta si el evento está cerca de infraestructura crítica."""
    infra_keywords = [
        "hospital", "colegio", "escuela", "base", "puente", "mercado",
        "central", "aeropuerto", "comisaria", "estacion", "planta",
        "embajada", "municipalidad", "palacio", "congreso",
    ]
    if not event.location and not event.title:
        return 0.3
    text = f"{event.title or ''} {event.location or ''}".lower()
    matches = sum(1 for kw in infra_keywords if kw in text)
    return min(0.3 + matches * 0.15, 1.0)

def route_disruption_signal(event: Event) -> float:
    """Detecta si el evento afecta rutas de transporte."""
    route_keywords = [
        "panamericana", "carretera", "via", "ruta", "autopista", "tramo",
        "km", "bloqueo", "accidente", "restriccion", "desvio",
        "avenida", "calle", "jiron", "paso",
    ]
    text = f"{event.title or ''} {event.location or ''} {event.summary or ''}".lower()
    matches = sum(1 for kw in route_keywords if kw in text)
    return min(0.2 + matches * 0.12, 1.0)

def operational_impact_signal(event: Event) -> float:
    """Mide el impacto operacional combinando factores."""
    score = 0.2
    if event.risk_score > 0.7:
        score += 0.2
    if event.is_spike:
        score += 0.2
    if event.mentions_count > 5:
        score += 0.15
    if event.source_diversity > 3:
        score += 0.15
    if event.location:
        score += 0.1
    return min(score, 1.0)

def confidence_score_signal(event: Event, sources: Optional[list] = None) -> float:
    """Calcula nivel de confianza basado en fuentes y datos."""
    score = 0.3
    if event.mentions_count >= 3:
        score += 0.2
    if event.source_diversity >= 3:
        score += 0.2
    if event.location:
        score += 0.1
    if event.lat and event.lng:
        score += 0.1
    if sources:
        rep = source_reputation_signal(sources)
        score += rep * 0.2
    return min(score, 1.0)

def duplicate_probability_signal(event: Event, similar_count: int = 0) -> float:
    """Evalúa probabilidad de duplicado basado en eventos similares."""
    base = 0.1
    if similar_count > 0:
        base += min(similar_count * 0.15, 0.6)
    if event.mentions_count == 1 and event.source_diversity == 1:
        base += 0.15
    return min(base, 0.85)

def misinformation_risk_signal(event: Event, sources: Optional[list] = None) -> float:
    """Evalúa riesgo de desinformación."""
    score = 0.3
    if not event.location:
        score += 0.15
    if event.mentions_count <= 1:
        score += 0.2
    if event.source_diversity <= 1:
        score += 0.15
    if sources:
        rep = source_reputation_signal(sources)
        if rep < 0.4:
            score += 0.2
    if getattr(event, "has_social_source", False):
        score += 0.1
    return min(score, 1.0)

def escalation_probability_signal(event: Event) -> float:
    """Evalúa probabilidad de escalamiento del incidente."""
    score = 0.2
    escalation_types = {
        "protesta": 0.7, "bloqueo": 0.7, "disturbio": 0.8, "paro": 0.6,
        "marcha": 0.5, "concentracion": 0.5, "toma": 0.7,
        "security": 0.6, "social_event": 0.5,
    }
    text = f"{event.title or ''} {event.summary or ''}".lower()
    for kw, val in escalation_types.items():
        if kw in text:
            score = max(score, val)
    if event.is_spike:
        score += 0.15
    if event.mentions_count > 3:
        score += 0.1
    if event.source_diversity > 2:
        score += 0.1
    return min(score, 1.0)

def resource_distance_signal(event: Event, nearest_unit_km: Optional[float] = None) -> float:
    """Evalúa distancia al recurso más cercano (inversa)."""
    if nearest_unit_km is None:
        return 0.5
    if nearest_unit_km < 1:
        return 0.9
    if nearest_unit_km < 5:
        return 0.7
    if nearest_unit_km < 15:
        return 0.5
    if nearest_unit_km < 30:
        return 0.3
    return 0.1

def response_time_signal(event: Event, estimated_minutes: Optional[float] = None) -> float:
    """Evalúa tiempo estimado de respuesta (inverso)."""
    if estimated_minutes is None:
        return 0.5
    if estimated_minutes < 5:
        return 0.9
    if estimated_minutes < 15:
        return 0.7
    if estimated_minutes < 30:
        return 0.5
    if estimated_minutes < 60:
        return 0.3
    return 0.1
