import time
import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.kafka_producer import produce
from app.core.kafka_consumer import get_consumer, send_to_dlq, commit_if_manual
from app.core.kafka_config import TOPICS
from app.core.redis_cache import cache
from app.core.metrics import metrics
from app.services.event_engine import process_event
from app.services.streaming.contracts import NlpResultMessage, EventResultMessage

from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)


def run_event_consumer():
    topic = TOPICS["nlp_results"]
    while True:
        consumer = get_consumer(topic)
        if consumer is None:
            time.sleep(10)
            continue

        try:
            for message in consumer:
                raw = message.value
                db: Session = SessionLocal()
                try:
                    if not isinstance(raw, dict):
                        raise ValueError("mensaje no es un objeto JSON")

                    nlp_data = NlpResultMessage.model_validate(raw).model_dump()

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
                        db.rollback()
                        continue

                    event_payload = EventResultMessage(
                        event_id=event.id,
                        title=event.title,
                        type=event.type,
                        summary=event.summary or "",
                        location=event.location,
                        mentions_count=event.mentions_count,
                        source_diversity=event.source_diversity,
                        source=nlp_data.get("source") or "unknown",
                        nlp_data=nlp_data,
                        pipeline_trace_id=nlp_data.get("pipeline_trace_id"),
                    ).model_dump()

                    produce("event_results", event_payload)
                    metrics.record_pipeline("event", success=True)

                    cache.set_event_state(event.id, {
                        "title": event.title,
                        "type": event.type,
                        "mentions": event.mentions_count,
                        "updated_at": utcnow().isoformat(),
                    })
                    cache.track_recent_event(event.id, event.type, event.location)

                    db.commit()
                    commit_if_manual(consumer)

                except Exception as inner_e:
                    db.rollback()
                    logger.error(f"[Event Consumer] Processing error: {inner_e}")
                    metrics.record_pipeline("event", success=False)
                    if isinstance(raw, dict):
                        send_to_dlq(topic, raw, str(inner_e))
                    commit_if_manual(consumer)
                finally:
                    db.close()
        except Exception as e:
            logger.error(f"[Event Consumer] Error: {e}, reconnecting in 10s...")
            time.sleep(10)