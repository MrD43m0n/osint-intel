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
from app.services.risk_engine.engine import calculate_risk, classify_risk, generate_alert_if_needed
from app.models.event import Event

logger = logging.getLogger(__name__)


def run_risk_consumer():
    # Una sola conexión mientras funcione (ver nlp_consumer.py, PR-14).
    consumer = None
    while True:
        if consumer is None:
            consumer = get_consumer(TOPICS["event_results"], group_id=CONSUMER_GROUPS["risk"])
            if consumer is None:
                time.sleep(10)
                continue

        try:
            for message in consumer:
                if is_invalid_message(message.value):
                    logger.error("Mensaje Kafka no válido descartado (offset=%s): %s", message.offset, message.value.error)
                    continue
                event_payload = message.value

                db: Session = SessionLocal()
                parent_context = extract_trace_context_from_kafka_headers(message.headers)
                with start_span(
                    "pipeline.risk_consumer.process_item",
                    parent_context=parent_context,
                    **{
                        "pipeline.trace_id": event_payload.get("pipeline_trace_id"),
                        "pipeline.stage": "risk",
                        "event.id": event_payload.get("event_id"),
                    },
                ) as span:
                    try:
                        event_id = event_payload.get("event_id")
                        db_event = db.query(Event).filter(Event.id == event_id).first()

                        if not db_event:
                            logger.warning(f"Event id={event_id} not found in DB, skipping")
                            continue

                        nlp_data = event_payload.get("nlp_data", {})
                        sources = [event_payload.get("source", "unknown")]

                        score = calculate_risk(db_event, nlp_data=nlp_data, sources=sources)["score"]
                        level = classify_risk(score)

                        # process_event ya creó una alerta con el nivel anterior: solo se genera
                        # otra si los datos de NLP y de la fuente cambian ese nivel.
                        if level != db_event.risk_level:
                            generate_alert_if_needed(db, db_event, nlp_data=nlp_data, sources=sources)
                        db_event.risk_score = score
                        db_event.risk_level = level

                        db.commit()

                        if span is not None:
                            span.set_attribute("risk.score", float(score))
                            span.set_attribute("risk.level", db_event.risk_level or "")

                        risk_result = {
                            "event_id": db_event.id,
                            "title": db_event.title,
                            "risk_score": db_event.risk_score,
                            "risk_level": db_event.risk_level,
                            "pipeline_trace_id": event_payload.get("pipeline_trace_id"),
                            "signals": {
                                "mentions": db_event.mentions_count,
                                "type": db_event.type,
                                "spike_score": getattr(db_event, "spike_score", 0),
                                "is_spike": getattr(db_event, "is_spike", False),
                            },
                        }

                        outgoing_headers = inject_trace_context_as_kafka_headers()
                        produce("risk_results", risk_result, headers=outgoing_headers)
                        metrics.record_pipeline("risk", success=True)

                        cache.set_risk_score(
                            db_event.id,
                            db_event.risk_score,
                            db_event.risk_level,
                            risk_result["signals"],
                        )

                        if db_event.risk_level in ["alto", "critico"]:
                            alert_payload = {
                                "event_id": db_event.id,
                                "severity": db_event.risk_level,
                                "risk_score": db_event.risk_score,
                                "message": f"Evento {db_event.title} clasificado como {db_event.risk_level.upper()}",
                                "timestamp": db_event.last_updated_at.isoformat() if db_event.last_updated_at else None,
                            }
                            produce("alerts", alert_payload, headers=outgoing_headers)
                            cache.push_alert(alert_payload)

                    except Exception as inner_e:
                        db.rollback()
                        logger.error(f"[Risk Consumer] Processing error for event_id={event_payload.get('event_id')}: {inner_e}")
                        metrics.record_pipeline("risk", success=False)
                        if span is not None:
                            span.record_exception(inner_e)
                    finally:
                        db.close()
        except Exception as e:
            logger.error(f"[Risk Consumer] Error: {e}, reconnecting in 10s...")
            close_consumer(consumer)
            consumer = None
            time.sleep(10)
