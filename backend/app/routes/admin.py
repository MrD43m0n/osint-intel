import logging
from io import StringIO
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.core.auth import require_role
from app.core.metrics import metrics

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_role("admin"))])


@router.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    from app.core.database import engine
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


@router.get("/export/events")
def export_events(
    limit: int = 1000,
    format: str = "json",
    db: Session = Depends(get_db),
):
    from app.models.event import Event
    events = db.query(Event).order_by(Event.created_at.desc()).limit(limit).all()

    if format == "csv":
        output = StringIO()
        output.write("id,title,type,summary,location,region,risk_score,risk_level,created_at\n")
        for e in events:
            output.write(f'"{e.id}","{e.title or ""}","{e.type or ""}","{(e.summary or "")[:200]}","{e.location or ""}","{e.region or ""}",{e.risk_score or 0},"{e.risk_level or ""}","{e.created_at or ""}"\n')
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=events_export.csv"},
        )

    return {
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "type": e.type,
                "summary": e.summary,
                "location": e.location,
                "region": e.region,
                "risk_score": e.risk_score,
                "risk_level": e.risk_level,
                "mentions_count": e.mentions_count,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in events
        ],
        "count": len(events),
    }


@router.get("/export/alerts")
def export_alerts(
    limit: int = 1000,
    db: Session = Depends(get_db),
):
    from app.models.alert import Alert
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).limit(limit).all()
    return {
        "alerts": [
            {
                "id": a.id,
                "event_id": a.event_id,
                "severity": a.severity,
                "message": a.message,
                "risk_score": a.risk_score,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ],
        "count": len(alerts),
    }


@router.post("/bridge/external-events")
def bridge_external_events_endpoint(
    since: str | None = None,
    limit: int = 200,
    source: str | None = None,
    dry_run: bool = True,
    db: Session = Depends(get_db),
):
    from app.services.external_bridge_service import bridge_external_events

    return bridge_external_events(
        db, since=since, limit=limit, source=source, dry_run=dry_run,
    )


@router.post("/geofences/evaluate")
def evaluate_geofences_endpoint(broadcast: bool = True, db: Session = Depends(get_db)):
    from app.services.geofence_service import evaluate_geofences

    return evaluate_geofences(db, broadcast=broadcast)


@router.get("/backup/status")
def get_backup_status():
    import os
    from datetime import datetime
    backup_dir = os.environ.get("BACKUP_DIR", "/backups/postgres")
    backups = []
    if os.path.isdir(backup_dir):
        for f in sorted(os.listdir(backup_dir), reverse=True):
            if f.endswith(".sql.gz"):
                path = os.path.join(backup_dir, f)
                stat = os.stat(path)
                backups.append({
                    "filename": f,
                    "size_bytes": stat.st_size,
                    "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                })
    return {
        "backup_dir": backup_dir,
        "total_backups": len(backups),
        "backups": backups[:20],
    }
