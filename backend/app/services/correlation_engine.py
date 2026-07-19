import uuid
import logging
from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.cop import Incident, IncidentSource

from app.services.correlation.engine import v1_engine as _engine

logger = logging.getLogger(__name__)

CORRELATION_THRESHOLDS = {
    "semantic": 0.78,
    "temporal_minutes": _engine.config.default_max_minutes,
    "distance_km": _engine.config.default_max_km,
    "entity_overlap": 0.3,
    "source_match": 0.5,
}


def compute_correlation_matrix(events: list[Event]) -> list[tuple[Event, Event, float, dict]]:
    pairs = []
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            a, b = events[i], events[j]
            score, signals = _engine.correlate_pair(a, b)
            if score >= _engine.config.default_min_similarity:
                round_signals = {k: round(v, 3) for k, v in signals.items()}
                pairs.append((a, b, round(score, 3), round_signals))

    pairs.sort(key=lambda x: x[2], reverse=True)
    return pairs


def cluster_events(events: list[Event], min_similarity: float = 0.45) -> list[list[Event]]:
    clusters = _engine.cluster(events, min_similarity)
    return clusters + [[e] for e in events if not any(e in c for c in clusters)]


def detect_duplicates(
    events: list[Event], threshold: float = 0.85,
) -> list[tuple[Event, Event, float]]:
    dup_dicts = _engine.find_duplicates(events, threshold)
    results = []
    for d in dup_dicts:
        if d["method"] == "semantic":
            results.append((d["source"], d["target"], round(d["score"], 3)))
    return results


def detect_coordinated_campaign(
    events: list[Event], time_window_minutes: int = 120,
) -> list[dict]:
    return _engine.detect_campaigns(events, time_window_minutes)


def build_incident_from_cluster(
    db: Session, events: list[Event], correlation_score: float = None,
) -> Optional[Incident]:
    if not events:
        return None

    sorted_events = sorted(events, key=lambda e: e.created_at or datetime.min)
    primary = sorted_events[0]

    title = primary.title or "Incidente correlacionado"
    event_types = [e.type for e in events if e.type]
    main_type = max(set(event_types), key=event_types.count) if event_types else "general"

    locations = [e.location for e in events if e.location]
    main_location = max(set(locations), key=locations.count) if locations else None

    lat = None
    lng = None
    for e in sorted_events:
        if e.lat and e.lng:
            lat, lng = e.lat, e.lng
            break

    descriptions = [e.summary or e.title for e in sorted_events[:3] if e.summary or e.title]
    description = " | ".join(descriptions)

    incident = Incident(
        id=uuid.uuid4(),
        incident_type=main_type,
        title=title,
        description=description[:1000],
        status="nuevo",
        severity=classify_from_events(events),
        confidence=correlation_score or 0.6,
        source_system="correlation_engine",
        location_text=main_location,
        region=getattr(primary, "region", None),
        province=getattr(primary, "province", None),
        district=getattr(primary, "district", None),
        lat=lat, lng=lng,
        related_incident_ids=[str(getattr(e, "id", "")) for e in events],
        source_name=f"Correlación de {len(events)} eventos",
        risk_score=max((e.risk_score or 0) for e in events),
    )
    db.add(incident)
    db.flush()

    for e in events:
        src = IncidentSource(
            id=uuid.uuid4(),
            incident_id=incident.id,
            source_type=getattr(e, "source", "") or "sistema",
            source_name=getattr(e, "source", "desconocida") or "desconocida",
            title=e.title,
            content_snippet=(e.summary or "")[:300],
            published_at=e.created_at,
            confidence=getattr(e, "risk_score", 0.5) or 0.5,
            is_primary=(e.id == primary.id),
        )
        db.add(src)

    db.commit()
    return incident


def classify_from_events(events: list[Event]) -> str:
    scores = [getattr(e, "risk_score", 0) or 0 for e in events]
    avg = sum(scores) / len(scores) if scores else 0
    if avg < 0.3:
        return "bajo"
    elif avg < 0.6:
        return "medio"
    elif avg < 0.8:
        return "alto"
    return "critico"
