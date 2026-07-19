import uuid
import logging
from datetime import datetime, timedelta
from app.utils.time_utils import utcnow
from typing import Optional
from sqlalchemy.orm import Session

from app.models.event import Event
from app.models.cop import Incident, IncidentSource
from app.models.c2_graph import CorrelationGroup

from app.services.correlation.engine import v2_engine as _engine

logger = logging.getLogger(__name__)

CORRELATION_WEIGHTS = dict(_engine.config.signal_weights)

def compute_correlation_score(event_a: Event, event_b: Event) -> tuple[float, dict]:
    return _engine.correlate_pair(event_a, event_b)

def find_duplicates(events: list[Event], threshold: float = 0.85) -> list[dict]:
    return _engine.find_duplicates(events, threshold)

def cluster_events(events: list[Event], min_similarity: float = 0.45) -> list[list[Event]]:
    return _engine.cluster(events, min_similarity)

def detect_coordinated_campaign(events: list[Event], time_window_minutes: int = 120) -> list[dict]:
    return _engine.detect_campaigns(events, time_window_minutes)

def compute_correlation_matrix(events: list[Event]) -> list[tuple[Event, Event, float, dict]]:
    pairs = []
    for i in range(len(events)):
        for j in range(i + 1, len(events)):
            a, b = events[i], events[j]
            score, signals = _engine.correlate_pair(a, b)
            if score >= 0.45:
                round_signals = {k: round(v, 3) for k, v in signals.items()}
                pairs.append((a, b, round(score, 3), round_signals))
    pairs.sort(key=lambda x: x[2], reverse=True)
    return pairs

def run_correlation(
    db: Session, time_window_minutes: int = 120, distance_km: float = 10.0,
    min_similarity: float = 0.45,
) -> list[CorrelationGroup]:
    cutoff = utcnow() - timedelta(minutes=time_window_minutes)
    events = db.query(Event).filter(Event.created_at >= cutoff).all()

    clusters = _engine.cluster(events, min_similarity)
    groups = []

    for cluster in clusters:
        if len(cluster) < 2:
            continue

        sorted_events = sorted(cluster, key=lambda e: e.created_at or datetime.min)
        sorted_events[0]

        event_types = [e.type for e in cluster if e.type]
        main_type = max(set(event_types), key=event_types.count) if event_types else None

        locations = [e.location for e in cluster if e.location]
        main_location = max(set(locations), key=locations.count) if locations else None

        sources = set()
        for e in cluster:
            src = getattr(e, "source", "") or ""
            if src:
                sources.add(src)

        time_span = None
        times = [e.created_at for e in cluster if e.created_at]
        if len(times) >= 2:
            time_span = (max(times) - min(times)).total_seconds() / 60

        score, _ = _engine.correlate_pair(cluster[0], cluster[-1])

        group = CorrelationGroup(
            id=uuid.uuid4(),
            correlation_score=score,
            event_ids=[str(e.id) for e in cluster],
            main_incident_id=None,
            primary_type=main_type,
            primary_location=main_location,
            narrative_keywords=list(set(
                kw for e in cluster
                for kw in (f"{e.title or ''} {e.summary or ''}".split())
                if len(kw) > 4
            ))[:20],
            source_count=len(sources),
            time_span_minutes=time_span,
            is_consolidated=False,
        )
        db.add(group)
        db.flush()
        groups.append(group)

    db.commit()
    return groups

def consolidate_group_to_incident(group_id: uuid.UUID, db: Session) -> Optional[Incident]:
    group = db.query(CorrelationGroup).filter(CorrelationGroup.id == group_id).first()
    if not group or not group.event_ids:
        return None

    events = db.query(Event).filter(Event.id.in_(group.event_ids)).all()
    if not events:
        return None

    sorted_events = sorted(events, key=lambda e: e.created_at or datetime.min)
    primary = sorted_events[0]

    event_types = [e.type for e in events if e.type]
    main_type = max(set(event_types), key=event_types.count) if event_types else "general"

    locations = [e.location for e in events if e.location]
    main_location = max(set(locations), key=locations.count) if locations else None

    lat, lng = None, None
    for e in sorted_events:
        if e.lat and e.lng:
            lat, lng = e.lat, e.lng
            break

    descriptions = [e.summary or e.title for e in sorted_events[:3] if e.summary or e.title]
    description = " | ".join(descriptions)

    risk_scores = [getattr(e, "risk_score", 0) or 0 for e in events]
    max_risk = max(risk_scores) if risk_scores else 0
    avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0

    from app.services.risk_engine.engine import classify_risk
    severity = classify_risk(avg_risk) if avg_risk else "informativo"

    incident = Incident(
        id=uuid.uuid4(),
        incident_type=main_type or "general",
        title=primary.title or "Incidente correlacionado",
        description=description[:2000],
        status="nuevo",
        severity=severity,
        confidence=min(0.5 + group.correlation_score * 0.3, 1.0),
        source_system="correlation_engine_v2",
        location_text=main_location,
        lat=lat, lng=lng,
        related_incident_ids=[str(eid) for eid in group.event_ids],
        source_name=f"Correlación de {len(events)} eventos",
        risk_score=max_risk * 100,
    )
    db.add(incident)
    db.flush()

    for e in sorted_events:
        src = IncidentSource(
            id=uuid.uuid4(),
            incident_id=incident.id,
            source_type=getattr(e, "source", "") or "sistema",
            source_name=getattr(e, "source", "desconocida") or "desconocida",
            title=e.title,
            content_snippet=(e.summary or e.title or "")[:300],
            published_at=e.created_at,
            confidence=getattr(e, "risk_score", 0.5) or 0.5,
            is_primary=(e.id == primary.id),
        )
        db.add(src)

    group.main_incident_id = incident.id
    group.is_consolidated = True
    db.commit()

    return incident
