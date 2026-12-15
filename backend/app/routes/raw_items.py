from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import uuid

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.rate_limiter import rate_limiter
from app.core.kafka_producer import produce
from app.core.redis_cache import cache
from app.core.tracing import inject_trace_context_as_kafka_headers
from app.services.ingestion_service import generate_demo_items, save_items, ingest_real_to_kafka
from app.services.nlp_service import analyze
from app.services.event_engine import process_event
from app.utils.content_hash import compute_content_hash

router = APIRouter(prefix="/raw-items", tags=["Raw Items"], dependencies=[Depends(get_current_user)])


@router.post("/ingest-demo", response_model=dict)
def ingest_demo(db: Session = Depends(get_db)):
    if not rate_limiter.check("ingest-demo", max_requests=5, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")

    items = generate_demo_items(10)
    saved_items = save_items(db, items)

    events_created = []

    for item in saved_items:
        text = f"{item.title} {item.content}"

        nlp_result = analyze(text, title=item.title)

        event_type = nlp_result.get("event_type", "general")

        event = process_event(
            db=db,
            title=item.title,
            event_type=event_type,
            summary=nlp_result.get("summary", text[:200]),
            location=nlp_result.get("location"),
            region=nlp_result.get("region"),
            district=nlp_result.get("district"),
            pipeline_trace_id=item.pipeline_trace_id,
        )

        events_created.append({
            "event_id": event.id,
            "title": event.title,
            "risk_level": event.risk_level,
            "mentions": event.mentions_count,
        })

    return {
        "raw_items_created": len(saved_items),
        "events_processed": len(events_created),
        "events": events_created,
    }


@router.post("/ingest-stream", response_model=dict)
def ingest_stream():
    if not rate_limiter.check("ingest-stream", max_requests=5, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")

    items = generate_demo_items(10)

    sent = 0
    for item in items:
        item["pipeline_trace_id"] = str(uuid.uuid4())
        item["content_hash"] = compute_content_hash(item, "title", "content", "source")
        # Reusa el span activo de FastAPI (auto-instrumentado por setup_tracing)
        # para que el trace del pipeline arranque desde esta request HTTP.
        outgoing_headers = inject_trace_context_as_kafka_headers()
        if produce("raw_items", item, headers=outgoing_headers):
            sent += 1

    return {
        "status": "queued" if sent > 0 else "kafka_unavailable",
        "items_sent": sent,
        "pipeline": "kafka-streaming",
    }


@router.post("/ingest-real", response_model=dict)
def ingest_real():
    if not rate_limiter.check("ingest-real", max_requests=2, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demasiadas solicitudes")
    return ingest_real_to_kafka()


@router.get("/alerts/realtime", response_model=dict)
def get_realtime_alerts():
    alerts = cache.pop_alerts(count=20)
    return {
        "alerts": alerts,
        "count": len(alerts),
    }


@router.get("/events/{event_id}/risk", response_model=dict)
def get_event_risk(event_id: int):
    state = cache.get_event_state(event_id)
    risk = cache.get_risk_score(event_id)
    return {
        "event_id": event_id,
        "state": state,
        "risk": risk,
    }
