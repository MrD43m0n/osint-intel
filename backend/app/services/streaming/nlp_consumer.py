import logging
import time
from app.services.nlp_service import analyze
from app.core.kafka_producer import produce
from app.core.kafka_consumer import get_consumer
from app.core.kafka_config import TOPICS
from app.core.metrics import metrics

logger = logging.getLogger(__name__)


def run_nlp_consumer():
    while True:
        consumer = get_consumer(TOPICS["raw_items"])
        if consumer is None:
            time.sleep(10)
            continue

        try:
            for message in consumer:
                try:
                    raw_item = message.value
                    text = f"{raw_item['title']} {raw_item['content']}"
                    nlp_result = analyze(text, title=raw_item['title'])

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
                        "pipeline_trace_id": raw_item.get("pipeline_trace_id"),
                    }

                    produce("nlp_results", enriched)
                    metrics.record_pipeline("nlp", success=True)
                except Exception as inner_e:
                    logger.error("NLP processing error: %s", inner_e)
                    metrics.record_pipeline("nlp", success=False)
        except Exception as e:
            logger.error("NLP Consumer error: %s, reconnecting in 10s...", e)
            time.sleep(10)
