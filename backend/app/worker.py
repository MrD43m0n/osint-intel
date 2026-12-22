"""Proceso worker (PR-32): pipeline Kafka y scheduler, sin servidor HTTP.

Se ejecuta con `python -m app.worker`. La API no corre estos jobs cuando RUN_BACKGROUND_JOBS=false
y recibe los eventos WebSocket de este proceso por Redis (WS_RELAY_PUBLISH en el worker).
"""
import logging
import os
import signal
import threading
import time

from app.services.background_jobs import start_background_jobs, stop_background_jobs

logger = logging.getLogger("app.worker")

# Latido para el healthcheck de Docker (PR-32 / decisión 8-B): el worker escribe la hora actual
# en este archivo cada HEARTBEAT_INTERVAL segundos. El healthcheck comprueba que sea reciente.
HEARTBEAT_FILE = os.environ.get("WORKER_HEARTBEAT_FILE", "/tmp/worker_heartbeat")
HEARTBEAT_INTERVAL = 15


def write_heartbeat(path: str = HEARTBEAT_FILE) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(str(time.time()))


def heartbeat_is_fresh(path: str = HEARTBEAT_FILE, max_age: float = 2 * HEARTBEAT_INTERVAL) -> bool:
    try:
        with open(path, encoding="utf-8") as fh:
            last = float(fh.read().strip())
    except (OSError, ValueError):
        return False
    return time.time() - last <= max_age


def _heartbeat_loop(stop: threading.Event, path: str = HEARTBEAT_FILE, interval: float = HEARTBEAT_INTERVAL) -> None:
    while not stop.is_set():
        try:
            write_heartbeat(path)
        except OSError as e:
            logger.warning("No se pudo escribir el latido del worker: %s", e)
        stop.wait(interval)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    stop = threading.Event()

    def _request_stop(signum, frame):  # noqa: ARG001
        logger.info("Señal %s recibida: deteniendo worker", signum)
        stop.set()

    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    scheduler = start_background_jobs()
    threading.Thread(target=_heartbeat_loop, args=(stop,), name="worker-heartbeat", daemon=True).start()
    logger.info("Worker en marcha")
    stop.wait()

    stop_background_jobs(scheduler)
    from app.core.kafka_producer import flush_producer

    flush_producer()
    logger.info("Worker detenido")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "healthcheck":
        sys.exit(0 if heartbeat_is_fresh() else 1)
    main()
