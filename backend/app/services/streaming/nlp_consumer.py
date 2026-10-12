import logging
import time

from app.services.nlp_service import analyze
from app.services.streaming.contracts import (
    NlpResultMessage,
    RawItemMessage,
    event_type_from,
)
from app.core.kafka_producer import produce
from app.core.kafka_consumer import get_consumer, send_to_dlq, commit_if_manual
from app.core.kafka_config import TOPICS
from app.core.metrics import metrics

logger = logging.getLogger(__name__)


def build_nlp_result(raw_item: dict) -> dict:
    """Enriquce un raw item con el resultado de NLP.

    Tolera mensajes incompletos y garantiza las claves que consumen las
    etapas siguientes (``language`` y ``event_type``), independientemente de
    lo que devuelva el servicio NLP.
    """
    raw = RawItemMessage.model_validate(raw_item)
    title = raw.title or ""
    content = raw.content or ""
    text = f"{title} {content}".strip()

    nlp_result = analyze(text, title=title) or {}

    enriched = {
        "raw_item_id": raw.id,
        "title": title,
        "content": content,
        "source": raw.source,
        "url": raw.url,
        "language": nlp_result.get("language") or "es",
        "entities": nlp_result.get("entities") or {},
        "entities_spacy": nlp_result.get("entities_spacy") or [],
        "keywords": nlp_result.get("keywords") or [],
        "summary": nlp_result.get("summary") or "",
        "event_type": event_type_from(nlp_result, text),
        "nlp_engine": nlp_result.get("nlp_engine") or "regex",
        "location": nlp_result.get("location"),
        "region": nlp_result.get("region"),
        "district": nlp_result.get("district"),
        "pipeline_trace_id": raw.pipeline_trace_id,
    }

    return NlpResultMessage.model_validate(enriched).model_dump()


def run_nlp_consumer():
    topic = TOPICS["raw_items"]
    while True:
        consumer = get_consumer(topic)
        if consumer is None:
            time.sleep(10)
            continue

        try:
            for message in consumer:
                raw_item = message.value
                try:
                    if not isinstance(raw_item, dict):
                        raise ValueError("mensaje no es un objeto JSON")

                    enriched = build_nlp_result(raw_item)

                    if not enriched.get("title") and not enriched.get("content"):
                        raise ValueError("mensaje sin title ni content")

                    produce("nlp_results", enriched)
                    metrics.record_pipeline("nlp", success=True)
                    commit_if_manual(consumer)
                except Exception as inner_e:
                    logger.error("NLP processing error: %s", inner_e)
                    metrics.record_pipeline("nlp", success=False)
                    if isinstance(raw_item, dict):
                        send_to_dlq(topic, raw_item, str(inner_e))
                    commit_if_manual(consumer)
        except Exception as e:
            logger.error("NLP Consumer error: %s, reconnecting in 10s...", e)
            time.sleep(10)
