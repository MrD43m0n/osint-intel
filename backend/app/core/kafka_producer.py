import logging
import threading
from kafka import KafkaProducer, errors
import json
import time
from app.core.kafka_config import KAFKA_BOOTSTRAP_SERVERS, TOPICS

logger = logging.getLogger(__name__)


class JSONSerializer:
    def __call__(self, obj):
        return json.dumps(obj, default=str).encode("utf-8")


_producer: KafkaProducer | None = None
_producer_available: bool = True
_last_attempt: float = 0
_RETRY_INTERVAL: float = 30.0
_lock = threading.Lock()


def get_producer() -> KafkaProducer | None:
    global _producer, _producer_available, _last_attempt

    with _lock:
        if _producer is not None:
            return _producer

        if not _producer_available:
            if time.time() - _last_attempt < _RETRY_INTERVAL:
                return None
            _producer_available = True

        _last_attempt = time.time()
        try:
            _producer = KafkaProducer(
                bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=JSONSerializer(),
                acks="all",
                retries=3,
                linger_ms=100,
                batch_size=16384,
                max_block_ms=2000,
                api_version_auto_timeout_ms=2000,
                request_timeout_ms=3000,
                connections_max_idle_ms=60000,
            )
            _producer_available = True
            return _producer
        except errors.NoBrokersAvailable:
            logger.warning("Producer: No brokers available")
            _producer_available = False
            _producer = None
            return None
        except Exception as e:
            logger.error("Producer connection error: %s", e)
            _producer_available = False
            _producer = None
            return None


def produce(topic_key: str, message: dict) -> bool:
    producer = get_producer()
    if producer is None:
        return False
    topic = TOPICS[topic_key]
    try:
        producer.send(topic, value=message)
        producer.flush()
        return True
    except Exception as e:
        logger.error("Error producing to '%s': %s", topic_key, e)
        return False


def produce_raw(topic: str, message: dict) -> bool:
    """Produce a un topic con nombre explícito (p. ej. una DLQ)."""
    producer = get_producer()
    if producer is None:
        return False
    try:
        producer.send(topic, value=message)
        producer.flush()
        return True
    except Exception as e:
        logger.error("Error producing to '%s': %s", topic, e)
        return False


def flush_producer():
    global _producer
    if _producer is not None:
        try:
            _producer.flush()
        except Exception as e:
            logger.warning("Producer flush error: %s", e)
