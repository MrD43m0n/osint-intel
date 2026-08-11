import logging

from app.utils.time_utils import utcnow
from sqlalchemy.orm import Session

from app.models.event import Event

from app.services.embedding_service import (
    get_embedding,
    cosine_similarity
)

from app.utils.vector_utils import (
    vector_to_json,
    json_to_vector
)

from app.services.risk_engine.engine import generate_alert_if_needed, calculate_risk, classify_risk
from app.services.spike_detector import detect_spike
from app.services.nlp_service import resolve_coordinates
from app.utils.content_hash import compute_content_hash

logger = logging.getLogger(__name__)

def find_similar_event(db: Session, title: str):
    query_embedding = get_embedding(title)
    best_event = None
    best_score = 0.0
    events = db.query(Event).filter(Event.embedding.isnot(None)).order_by(Event.last_updated_at.desc()).limit(500).all()
    for event in events:
        try:
            event_embedding = json_to_vector(event.embedding)
        except Exception:
            continue
        score = cosine_similarity(query_embedding, event_embedding)
        if score > best_score and score >= 0.78:
            best_score = score
            best_event = event
    return best_event

def apply_spike(db: Session, event: Event):
    spike = detect_spike(
        db,
        event_type=event.type,
        location=event.location
    )
    event.spike_score = spike.get("spike_score", 0.0)
    event.is_spike = spike.get("is_spike", False)
    return event

def process_event(
    db: Session,
    title: str,
    event_type: str,
    summary: str,
    location: str = None,
    region: str = None,
    district: str = None,
    source: str = None,
    pipeline_trace_id: str = None,
):

    now = utcnow()

    try:
        existing = find_similar_event(db, title)

        if existing:
            existing.mentions_count += 1
            existing.last_updated_at = now
            existing.summary = summary

            if location and not existing.location:
                existing.location = location
            if region and not existing.region:
                existing.region = region
            if district and not existing.district:
                existing.district = district

            if not existing.lat or not existing.lng:
                lat, lng = resolve_coordinates(
                    region=existing.region,
                    district=existing.district,
                    location=existing.location,
                )
                if lat and lng:
                    existing.lat = lat
                    existing.lng = lng

            if source:
                existing.source_diversity = max(existing.source_diversity or 1, 2)

            existing = apply_spike(db, existing)
            risk_result = calculate_risk(existing)
            existing.risk_score = risk_result["score"]
            existing.risk_level = classify_risk(risk_result["score"])
            generate_alert_if_needed(db, existing)

            db.commit()
            db.refresh(existing)
            return existing

        embedding = get_embedding(title)
        lat, lng = resolve_coordinates(region=region, district=district, location=location)

        new_event = Event(
            title=title,
            type=event_type,
            summary=summary,
            location=location or region,
            region=region,
            district=district,
            lat=lat,
            lng=lng,
            mentions_count=1,
            source_diversity=1,
            created_at=now,
            last_updated_at=now,
            embedding=vector_to_json(embedding),
            pipeline_trace_id=pipeline_trace_id,
            content_hash=compute_content_hash({"title": title, "type": event_type, "summary": summary, "location": location}, "title", "type", "summary"),
        )

        db.add(new_event)
        db.flush()

        new_event = apply_spike(db, new_event)
        risk_result = calculate_risk(new_event)
        new_event.risk_score = risk_result["score"]
        new_event.risk_level = classify_risk(risk_result["score"])
        generate_alert_if_needed(db, new_event)

        db.commit()
        db.refresh(new_event)
        return new_event

    except Exception as e:
        db.rollback()
        logger.error(f"process_event failed for title='{title[:80]}': {e}")
        return None