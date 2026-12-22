import time
import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.kafka_producer import produce
from app.core.kafka_consumer import close_consumer, get_consumer, is_invalid_message
from app.core.kafka_config import CONSUMER_GROUPS, TOPICS
from app.core.redis_cache import cache
from app.core.metrics import metrics
from app.core.tracing import (
    extract_trace_context_from_kafka_headers,
    inject_trace_context_as_kafka_headers,
    start_span,
)
from app.services.event_engine import process_event

from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

def run_event_consumer():
    # Una sola conexión mientras funcione (ver nlp_consumer.py, PR-14).
    consumer = None
    while True:
        if consumer is None:
            consumer = get_consumer(TOPICS["nlp_results"], group_id=CONSUMER_GROUPS["event"])
            if consumer is None:
                time.sleep(10)
                continue

        try:
            for message in consumer:
                if is_invalid_message(message.value):
                    logger.error("Mensaje Kafka no válido descartado (offset=%s): %s", message.offset, message.value.error)
                    continue
                nlp_data = message.value

                db: Session = SessionLocal()
                parent_context = extract_trace_context_from_kafka_headers(message.headers)
                with start_span(
                    "pipeline.event_consumer.process_item",
                    parent_context=parent_context,
                    **{
                        "pipeline.trace_id": nlp_data.get("pipeline_trace_id"),
                        "pipeline.stage": "event",
                        "raw_item.source": nlp_data.get("source"),
                    },
                ) as span:
                    try:
                        event = process_event(
                            db=db,
                            title=nlp_data["title"],
                            event_type=nlp_data["event_type"],
                            summary=nlp_data["summary"],
                            location=nlp_data.get("location"),
                            region=nlp_data.get("region"),
                            district=nlp_data.get("district"),
                            source=nlp_data.get("source"),
                            pipeline_trace_id=nlp_data.get("pipeline_trace_id"),
                        )

                        if event is None:
                            logger.warning(f"Skipping nlp result, process_event failed: {nlp_data.get('title', '')[:60]}")
                            metrics.record_pipeline("event", success=False)
                            continue

                        if span is not None:
                            span.set_attribute("event.id", event.id)
                            if nlp_data.get("ml_category") is not None:
                                span.set_attribute("nlp.ml_category", nlp_data["ml_category"])
                            if nlp_data.get("ml_confidence") is not None:
                                span.set_attribute("nlp.ml_confidence", nlp_data["ml_confidence"])

                        event_payload = {
                            "event_id": event.id,
                            "title": nlp_data["title"],
                            "type": event.type,
                            "summary": event.summary,
                            "location": event.location,
                            "mentions_count": event.mentions_count,
                            "source_diversity": event.source_diversity,
                            "source": nlp_data.get("source", "unknown"),
                            "nlp_data": nlp_data,
                            "pipeline_trace_id": nlp_data.get("pipeline_trace_id"),
                        }

                        outgoing_headers = inject_trace_context_as_kafka_headers()
                        produce("event_results", event_payload, headers=outgoing_headers)
                        metrics.record_pipeline("event", success=True)

                        cache.set_event_state(event.id, {
                            "title": event.title,
                            "type": event.type,
                            "mentions": event.mentions_count,
                            "updated_at": utcnow().isoformat(),
                        })
                        cache.track_recent_event(event.id, event.type, event.location)

                    except Exception as inner_e:
                        logger.error(f"[Event Consumer] Processing error: {inner_e}")
                        metrics.record_pipeline("event", success=False)
                        if span is not None:
                            span.record_exception(inner_e)
                    finally:
                        db.close()
        except Exception as e:
            logger.error(f"[Event Consumer] Error: {e}, reconnecting in 10s...")
            close_consumer(consumer)
            consumer = None
            time.sleep(10)
