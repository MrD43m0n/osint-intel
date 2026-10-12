import time
import logging
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.config import settings
from app.core.kafka_producer import produce
from app.core.kafka_consumer import get_consumer, send_to_dlq, commit_if_manual
from app.core.kafka_config import TOPICS
from app.core.redis_cache import cache
from app.core.metrics import metrics
from app.services.risk_engine.engine import (
    calculate_risk,
    classify_risk,
    maybe_generate_alert,
)
from app.services.streaming.contracts import EventResultMessage, RiskResultMessage
from app.models.event import Event

logger = logging.getLogger(__name__)


def run_risk_consumer():
    topic = TOPICS["event_results"]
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

                    payload = EventResultMessage.model_validate(raw)
                    event_id = payload.event_id
                    db_event = db.query(Event).filter(Event.id == event_id).first()

                    if not db_event:
                        logger.warning(f"Event id={event_id} not found in DB, skipping")
                        continue

                    nlp_data = dict(payload.nlp_data or {})
                    sources = [payload.source or "unknown"]

                    risk_result = calculate_risk(db_event, nlp_data=nlp_data, sources=sources)
                    score = float(risk_result["score"])

                    db_event.risk_score = score
                    db_event.risk_level = classify_risk(score)

                    alert = maybe_generate_alert(
                        db,
                        db_event,
                        risk_result=risk_result,
                        min_level=settings.ALERT_MIN_RISK_LEVEL,
                        dedupe=True,
                    )

                    risk_result_payload = RiskResultMessage(
                        event_id=db_event.id,
                        title=db_event.title or "",
                        risk_score=score,
                        risk_level=db_event.risk_level,
                        pipeline_trace_id=payload.pipeline_trace_id,
                        signals={
                            "mentions": db_event.mentions_count,
                            "type": db_event.type,
                            "spike_score": getattr(db_event, "spike_score", 0),
                            "is_spike": getattr(db_event, "is_spike", False),
                        },
                    ).model_dump()

                    db.commit()
                    metrics.record_pipeline("risk", success=True)

                    produce("risk_results", risk_result_payload)

                    cache.set_risk_score(
                        db_event.id,
                        score,
                        db_event.risk_level,
                        risk_result_payload["signals"],
                    )

                    if alert is not None:
                        alert_payload = {
                            "event_id": db_event.id,
                            "severity": alert.severity,
                            "risk_score": alert.risk_score,
                            "message": alert.message,
                            "timestamp": db_event.last_updated_at.isoformat() if db_event.last_updated_at else None,
                        }
                        produce("alerts", alert_payload)
                        cache.push_alert(alert_payload)

                    commit_if_manual(consumer)

                except Exception as inner_e:
                    db.rollback()
                    logger.error(f"[Risk Consumer] Processing error for event_id={raw.get('event_id') if isinstance(raw, dict) else '?'}: {inner_e}")
                    metrics.record_pipeline("risk", success=False)
                    if isinstance(raw, dict):
                        send_to_dlq(topic, raw, str(inner_e))
                    commit_if_manual(consumer)
                finally:
                    db.close()
        except Exception as e:
            logger.error(f"[Risk Consumer] Error: {e}, reconnecting in 10s...")
            time.sleep(10)