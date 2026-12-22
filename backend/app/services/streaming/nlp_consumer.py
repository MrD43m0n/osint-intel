import logging
import time
from app.services.nlp_service import analyze
from app.services.classifier_trainer import classify
from app.core.kafka_producer import produce
from app.core.kafka_consumer import close_consumer, get_consumer, is_invalid_message
from app.core.kafka_config import CONSUMER_GROUPS, TOPICS
from app.core.metrics import metrics
from app.core.tracing import (
    extract_trace_context_from_kafka_headers,
    inject_trace_context_as_kafka_headers,
    start_span,
)

logger = logging.getLogger(__name__)


def run_nlp_consumer():
    # Una sola conexión mientras funcione: el iterador termina por consumer_timeout_ms, y
    # recrear el consumidor en cada vuelta rebalanceaba el grupo cada segundo (PR-14).
    consumer = None
    while True:
        if consumer is None:
            consumer = get_consumer(TOPICS["raw_items"], group_id=CONSUMER_GROUPS["nlp"])
            if consumer is None:
                time.sleep(10)
                continue

        try:
            for message in consumer:
                if is_invalid_message(message.value):
                    logger.error("Mensaje Kafka no válido descartado (offset=%s): %s", message.offset, message.value.error)
                    continue
                try:
                    raw_item = message.value
                except Exception as inner_e:
                    logger.error("NLP processing error: %s", inner_e)
                    metrics.record_pipeline("nlp", success=False)
                    continue

                parent_context = extract_trace_context_from_kafka_headers(message.headers)
                with start_span(
                    "pipeline.nlp_consumer.process_item",
                    parent_context=parent_context,
                    **{
                        "pipeline.trace_id": raw_item.get("pipeline_trace_id"),
                        "pipeline.stage": "nlp",
                        "raw_item.id": raw_item.get("id"),
                        "raw_item.source": raw_item.get("source"),
                    },
                ) as span:
                    try:
                        text = f"{raw_item['title']} {raw_item['content']}"
                        nlp_result = analyze(text, title=raw_item['title'])

                        ml_category = None
                        ml_confidence = None
                        ml_method = None
                        try:
                            ml_result = classify(text)
                            ml_category = ml_result.get("category")
                            ml_confidence = ml_result.get("confidence")
                            ml_method = ml_result.get("method")
                        except Exception as ml_e:
                            logger.error("ML classifier error: %s", ml_e)

                        enriched = {
                            "raw_item_id": raw_item.get("id"),
                            "title": raw_item["title"],
                            "content": raw_item["content"],
                            "source": raw_item.get("source"),
                            "url": raw_item.get("url"),
                            "language": nlp_result["language"],
                            "entities": nlp_result["entities"],
                            "keywords": nlp_result["keywords"],
                            "summary": nlp_result["summary"],
                            "event_type": nlp_result["event_type"],
                            "location": nlp_result.get("location"),
                            "region": nlp_result.get("region"),
                            "district": nlp_result.get("district"),
                            "ml_category": ml_category,
                            "ml_confidence": ml_confidence,
                            "ml_method": ml_method,
                            "pipeline_trace_id": raw_item.get("pipeline_trace_id"),
                        }

                        outgoing_headers = inject_trace_context_as_kafka_headers()
                        produce("nlp_results", enriched, headers=outgoing_headers)
                        metrics.record_pipeline("nlp", success=True)
                        if span is not None:
                            span.set_attribute("nlp.event_type", nlp_result["event_type"] or "")
                            span.set_attribute("nlp.ml_category", ml_category or "")
                    except Exception as inner_e:
                        logger.error("NLP processing error: %s", inner_e)
                        metrics.record_pipeline("nlp", success=False)
                        if span is not None:
                            span.record_exception(inner_e)
        except Exception as e:
            logger.error("NLP Consumer error: %s, reconnecting in 10s...", e)
            close_consumer(consumer)
            consumer = None
            time.sleep(10)
