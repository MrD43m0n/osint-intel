from app.core.config import settings

KAFKA_BOOTSTRAP_SERVERS = settings.KAFKA_BOOTSTRAP_SERVERS

TOPICS = {
    "raw_items": "raw-items",
    "nlp_results": "nlp-results",
    "event_results": "event-results",
    "risk_results": "risk-results",
    "alerts": "alerts",
}

TOPIC_PARTITIONS = 3
TOPIC_REPLICATION_FACTOR = 1

CONSUMER_GROUP = "osint-intel-pipeline"

# Tiempo de espera de mensajes antes de ceder el hilo del consumidor.
# Valores muy bajos provocan recreación constante del consumidor (~1 s).
CONSUMER_TIMEOUT_MS = 30000

# Sufijo de la cola de descartes (Dead Letter Queue) por topic.
DLQ_SUFFIX = ".dlq"


def dlq_topic(topic: str) -> str:
    """Nombre del topic DLQ asociado a ``topic`` (p. ej. ``raw-items.dlq``)."""
    return f"{topic}{DLQ_SUFFIX}"

