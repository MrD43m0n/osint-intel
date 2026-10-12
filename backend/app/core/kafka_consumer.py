import logging
from kafka import KafkaConsumer, errors
import json
import time
from app.core.config import settings
from app.core.kafka_config import (
    KAFKA_BOOTSTRAP_SERVERS,
    CONSUMER_GROUP,
    CONSUMER_TIMEOUT_MS,
    dlq_topic,
)
from app.core.kafka_producer import produce_raw

logger = logging.getLogger(__name__)


class JSONDeserializer:
    def __call__(self, bytes_obj):
        return json.loads(bytes_obj.decode("utf-8"))


def get_consumer(topic: str, retries: int = 3, delay: int = 5,
                 group_id: str | None = None) -> KafkaConsumer | None:
    for attempt in range(retries):
        try:
            return KafkaConsumer(
                topic,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_deserializer=JSONDeserializer(),
                group_id=group_id or CONSUMER_GROUP,
                auto_offset_reset="earliest",
                enable_auto_commit=not settings.KAFKA_MANUAL_COMMIT,
                consumer_timeout_ms=CONSUMER_TIMEOUT_MS,
                api_version_auto_timeout_ms=2000,
            )
        except errors.NoBrokersAvailable:
            if attempt < retries - 1:
                logger.warning("No brokers available for topic '%s', retrying in %ss...", topic, delay)
                time.sleep(delay)
            else:
                logger.error("No brokers available for topic '%s' after %s attempts", topic, retries)
                return None
        except Exception as e:
            logger.error("Error connecting to topic '%s': %s", topic, e)
            return None
    return None


def send_to_dlq(topic: str, payload: dict, reason: str) -> bool:
    """Deriva un mensaje no procesable a la DLQ del topic con el motivo."""
    dlq = dlq_topic(topic)
    envelope = {
        "source_topic": topic,
        "reason": reason,
        "payload": payload,
        "failed_at": time.time(),
    }
    ok = produce_raw(dlq, envelope)
    if ok:
        logger.warning("Mensaje derivado a DLQ '%s': %s", dlq, reason)
    else:
        logger.error("No se pudo derivar a DLQ '%s' (Kafka no disponible)", dlq)
    return ok


def commit_if_manual(consumer: KafkaConsumer) -> None:
    """Confirma offsets sólo cuando el commit manual está activo."""
    if settings.KAFKA_MANUAL_COMMIT:
        try:
            consumer.commit()
        except Exception as e:  # pragma: no cover - depende de Kafka
            logger.error("Error al confirmar offset: %s", e)

