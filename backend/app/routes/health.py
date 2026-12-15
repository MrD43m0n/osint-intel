import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from time import time

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


def _check_db() -> dict:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok"}
    except Exception as e:
        logger.warning("Health check DB failed: %s", e)
        return {"status": "error", "detail": str(e)}


def _check_redis() -> dict:
    try:
        import redis as redis_module
        r = redis_module.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
        r.ping()
        r.close()
        return {"status": "ok"}
    except Exception as e:
        logger.warning("Health check Redis failed: %s", e)
        return {"status": "error", "detail": str(e)}


def _check_kafka() -> dict:
    try:
        from kafka import KafkaAdminClient
        from kafka.errors import NoBrokersAvailable
        admin = KafkaAdminClient(
            bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
            client_id="health_check",
            request_timeout_ms=2000,
            api_version_auto_timeout_ms=2000,
        )
        cluster = admin.describe_cluster()
        admin.close()
        return {"status": "ok", "brokers": len(cluster.get("brokers", []))}
    except NoBrokersAvailable:
        return {"status": "error", "detail": "No brokers available"}
    except Exception as e:
        logger.warning("Health check Kafka failed: %s", e)
        return {"status": "error", "detail": str(e)}


def _check_pool() -> dict:
    try:
        pool = engine.pool
        return {
            "status": "ok",
            "size": pool.size(),
            "checked_in": pool.checkedin(),
            "checked_out": pool.checkedout(),
            "overflow": pool.overflow(),
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@router.get(
    "/health",
    summary="Chequeo de salud detallado (DB, Redis, Kafka, connection pool)",
    description="""Ejecuta en paralelo (hilos) un chequeo de PostgreSQL, Redis, Kafka y del pool de
conexiones de SQLAlchemy, con timeout de 5s por chequeo.

No requiere autenticación. Siempre responde HTTP 200; el estado de salud real va en el body
(`status: "ok"` si todos los servicios están `ok`, `status: "degraded"` si alguno falla).""",
)
def health():
    start = time()
    checks = {
        "database": _check_db,
        "redis": _check_redis,
        "kafka": _check_kafka,
        "connection_pool": _check_pool,
    }
    results = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        fut_map = {ex.submit(fn): name for name, fn in checks.items()}
        for fut in as_completed(fut_map):
            name = fut_map[fut]
            try:
                results[name] = fut.result(timeout=5)
            except Exception as e:
                results[name] = {"status": "error", "detail": str(e)}

    all_ok = all(s["status"] == "ok" for s in results.values())

    return {
        "status": "ok" if all_ok else "degraded",
        "uptime_seconds": round(time() - start, 3),
        "services": results,
    }


@router.get(
    "/health/live",
    summary="Liveness probe",
    description="""Chequeo mínimo de "el proceso está vivo", sin verificar dependencias externas.

No requiere autenticación. Pensado para el `livenessProbe` de Kubernetes/Docker: siempre responde
HTTP 200 mientras el proceso de FastAPI esté corriendo.""",
)
def health_live():
    return {"status": "alive"}


@router.get(
    "/health/ready",
    summary="Readiness probe (DB + Redis)",
    description="""Chequeo de "está listo para recibir tráfico": verifica PostgreSQL y Redis
(no verifica Kafka).

No requiere autenticación. Pensado para el `readinessProbe` de Kubernetes/Docker. Siempre responde
HTTP 200; el estado real va en el body (`status: "ready"` o `"not_ready"`).""",
)
def health_ready():
    db = _check_db()
    redis = _check_redis()
    ready = db["status"] == "ok" and redis["status"] == "ok"
    return {
        "status": "ready" if ready else "not_ready",
        "services": {
            "database": db,
            "redis": redis,
        },
    }
