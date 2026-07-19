import logging
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.core.auth import require_role
from app.core.metrics import metrics

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_role("admin"))])


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    db_stats = {}
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT schemaname, relname, n_live_tup FROM pg_stat_user_tables ORDER BY n_live_tup DESC"))
            db_stats = {row[1]: row[2] for row in result}
    except Exception:
        pass

    return {
        "metrics": metrics.get_stats(),
        "database_tables": db_stats,
    }


@router.post("/stats/reset")
def reset_stats():
    metrics.reset()
    return {"status": "ok", "message": "Metrics reset"}


@router.get("/pipeline-status")
def get_pipeline_status():
    from app.core.kafka_producer import get_producer

    producer_ok = get_producer() is not None
    redis_ok = False
    try:
        import redis as redis_module
        from app.core.config import settings
        r = redis_module.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        r.ping()
        r.close()
        redis_ok = True
    except Exception:
        pass

    return {
        "kafka_producer": "ok" if producer_ok else "degraded",
        "redis": "ok" if redis_ok else "degraded",
        "metrics": metrics.get_stats(),
    }


@router.get("/audit/recent")
def get_recent_audit(
    limit: int = 50,
    db: Session = Depends(get_db),
):
    from app.models.audit_log import AuditLog
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "logs": [
            {
                "id": log.id,
                "user": log.username,
                "action": log.action,
                "resource": log.resource,
                "outcome": log.outcome,
                "correlation_id": log.correlation_id,
                "ip": log.ip_address,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            for log in logs
        ],
        "count": len(logs),
    }


from app.core.database import engine  # noqa: E402
