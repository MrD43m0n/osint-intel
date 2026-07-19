import logging
import threading
from app.services.streaming.nlp_consumer import run_nlp_consumer
from app.services.streaming.event_consumer import run_event_consumer
from app.services.streaming.risk_consumer import run_risk_consumer

logger = logging.getLogger(__name__)


def start_pipeline():
    threads = []

    for target, name in [
        (run_nlp_consumer, "nlp-consumer"),
        (run_event_consumer, "event-consumer"),
        (run_risk_consumer, "risk-consumer"),
    ]:
        t = threading.Thread(target=target, name=name, daemon=True)
        t.start()
        threads.append(t)
        logger.info("Pipeline started %s", name)

    return threads
