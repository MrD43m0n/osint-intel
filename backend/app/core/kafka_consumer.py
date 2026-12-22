import logging
from kafka import KafkaConsumer, errors
import json
import time
from app.core.kafka_config import KAFKA_BOOTSTRAP_SERVERS, CONSUMER_GROUP

logger = logging.getLogger(__name__)


class InvalidMessage:
    """Marcador de un mensaje que no es JSON válido. Se devuelve en lugar de lanzar: si el
    deserializador lanzara, el consumidor reconectaría en el mismo offset y reprocesaría el
    mensaje sin fin (PR-62)."""

    def __init__(self, error: str):
        self.error = error


def is_invalid_message(value) -> bool:
    return isinstance(value, InvalidMessage)


class JSONDeserializer:
    def __call__(self, bytes_obj):
        try:
            return json.loads(bytes_obj.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            return InvalidMessage(str(e))


def close_consumer(consumer: KafkaConsumer | None) -> None:
    """Cierra un consumidor liberando sus conexiones. Nunca lanza excepción."""
    if consumer is None:
        return
    try:
        consumer.close()
    except Exception as e:
        logger.warning("Error cerrando consumidor Kafka: %s", e)


def get_consumer(topic: str, group_id: str = CONSUMER_GROUP, retries: int = 3, delay: int = 5) -> KafkaConsumer | None:
    for attempt in range(retries):
        try:
            return KafkaConsumer(
                topic,
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_deserializer=JSONDeserializer(),
                group_id=group_id,
                auto_offset_reset="earliest",
                enable_auto_commit=True,
                consumer_timeout_ms=1000,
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
