"""Proceso worker (PR-32): pipeline Kafka y scheduler, sin servidor HTTP.

Se ejecuta con `python -m app.worker`. La API no corre estos jobs cuando RUN_BACKGROUND_JOBS=false
y recibe los eventos WebSocket de este proceso por Redis (WS_RELAY_PUBLISH en el worker).
"""
import logging
import signal
import threading

from app.services.background_jobs import start_background_jobs, stop_background_jobs

logger = logging.getLogger("app.worker")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = threading.Event()

    def _request_stop(signum, frame):  # noqa: ARG001
        logger.info("Señal %s recibida: deteniendo worker", signum)
        stop.set()

    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    scheduler = start_background_jobs()
    logger.info("Worker en marcha")
    stop.wait()

    stop_background_jobs(scheduler)
    from app.core.kafka_producer import flush_producer

    flush_producer()
    logger.info("Worker detenido")


if __name__ == "__main__":
    main()
