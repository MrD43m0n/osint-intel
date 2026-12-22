"""Pipeline de streaming y scheduler de fondo (PR-32).

Se arrancan desde el lifespan de la API o desde el proceso worker (app/worker.py), según
RUN_BACKGROUND_JOBS. Aquí vive el mismo código que antes estaba en el lifespan.
"""
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


def start_background_jobs():
    """Arranca el pipeline Kafka y el scheduler. Devuelve el scheduler o None."""
    scheduler = None
    try:
        from app.services.streaming.pipeline import start_pipeline
        start_pipeline()
        logger.info("Streaming pipeline started")
    except Exception as e:
        logger.warning("Streaming pipeline not started: %s", e)

    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from app.services.ingestion_service import ingest_real_to_kafka
        from app.services.external_persistence import sync_external_sources

        if settings.INGESTION_ENABLED or settings.RETENTION_ENABLED:
            scheduler = BackgroundScheduler()

        if settings.INGESTION_ENABLED:
            scheduler.add_job(
                ingest_real_to_kafka,
                "interval",
                minutes=settings.INGESTION_INTERVAL_MINUTES,
                id="real_ingestion",
                replace_existing=True,
            )
            # Persistencia de fuentes externas fuera de los GET (PR-63).
            scheduler.add_job(
                sync_external_sources,
                "interval",
                minutes=settings.INGESTION_INTERVAL_MINUTES,
                id="external_persistence",
                replace_existing=True,
            )
            logger.info("Auto-ingestion scheduled every %s minutes", settings.INGESTION_INTERVAL_MINUTES)
        else:
            logger.info("Auto-ingestion disabled via INGESTION_ENABLED=False")

        if settings.RETENTION_ENABLED:
            from app.services.retention_service import run_retention

            scheduler.add_job(
                run_retention,
                "interval",
                hours=settings.RETENTION_INTERVAL_HOURS,
                id="data_retention",
                replace_existing=True,
            )
            logger.info("Data retention scheduled every %s hours", settings.RETENTION_INTERVAL_HOURS)

        if scheduler:
            scheduler.start()
    except Exception as e:
        logger.warning("Scheduler not started: %s", e)

    return scheduler


def stop_background_jobs(scheduler) -> None:
    if scheduler:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler shut down")
