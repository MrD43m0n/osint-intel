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
