import logging
from io import StringIO
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.core.auth import require_role
from app.core.metrics import metrics

logger = logging.getLogger(__name__)

# Todo el router exige rol admin (`require_role("admin")` a nivel de router, ver app/core/auth.py):
# 401 si no hay sesión válida (get_current_user), 403 si el usuario autenticado no tiene rol admin
# (require_role). Ambos códigos se documentan en `responses` de cada endpoint.
_ADMIN_RESPONSES = {
    401: {"description": "No autenticado (token ausente, inválido o expirado)"},
    403: {"description": "Autenticado pero sin rol admin"},
}

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_role("admin"))])


@router.get(
    "/stats",
    summary="Estadísticas operativas del sistema (admin)",
    description="""Devuelve métricas internas de la aplicación (`app.core.metrics.metrics.get_stats()`) junto con el tamaño de cada tabla de PostgreSQL (`n_live_tup` de `pg_stat_user_tables`).

    Solo accesible con rol admin. Si la consulta a `pg_stat_user_tables` falla, `database_tables` se devuelve vacío en vez de fallar la respuesta completa.
    """,
    responses=_ADMIN_RESPONSES,
)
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


@router.post(
    "/stats/reset",
    summary="Reiniciar los contadores de métricas en memoria (admin)",
    description="""Pone a cero los contadores internos de `app.core.metrics.metrics` (los mismos expuestos por `GET /admin/stats` y `GET /metrics`). Efecto secundario real: pierde el historial acumulado de métricas desde el último reinicio del proceso; no afecta datos persistidos en la base de datos.

    Solo accesible con rol admin.
    """,
    responses=_ADMIN_RESPONSES,
)
def reset_stats():
    metrics.reset()
    return {"status": "ok", "message": "Metrics reset"}


@router.get(
    "/pipeline-status",
    summary="Estado de salud de Kafka y Redis (admin)",
    description="""Verifica en vivo si el productor de Kafka está inicializado (`app.core.kafka_producer.get_producer()`) y si Redis responde a un `PING` (con timeout de 2s), además de las métricas acumuladas.

    Solo accesible con rol admin. No levanta errores propios: si Kafka o Redis no están disponibles, se reporta `"degraded"` en el campo correspondiente en vez de fallar la respuesta.
    """,
    responses=_ADMIN_RESPONSES,
)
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


@router.get(
    "/audit/recent",
    summary="Últimas entradas del log de auditoría (admin)",
    description="""Devuelve las entradas más recientes de `audit_log` (usuario, acción, recurso, resultado, correlation id, IP, fecha), ordenadas por fecha de creación descendente.

    Solo accesible con rol admin.
    """,
    responses=_ADMIN_RESPONSES,
)
def get_recent_audit(
    limit: int = Query(50, description="Número máximo de entradas de auditoría a devolver"),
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


@router.get(
    "/export/events",
    summary="Exportar eventos a JSON o CSV (admin)",
    description="""Exporta los eventos más recientes (`events`, ordenados por `created_at` descendente) en formato JSON (por defecto) o CSV (`format=csv`, devuelto como `StreamingResponse` con `Content-Disposition: attachment`).

    Solo accesible con rol admin.
    """,
    responses=_ADMIN_RESPONSES,
)
def export_events(
    limit: int = Query(1000, description="Número máximo de eventos a exportar"),
    format: str = Query("json", description="Formato de salida: 'json' (default) o 'csv' (descarga como archivo adjunto)"),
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


@router.get(
    "/export/alerts",
    summary="Exportar alertas a JSON (admin)",
    description="""Exporta las alertas más recientes (`alerts`, ordenadas por `created_at` descendente) en formato JSON.

    Solo accesible con rol admin.
    """,
    responses=_ADMIN_RESPONSES,
)
def export_alerts(
    limit: int = Query(1000, description="Número máximo de alertas a exportar"),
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


@router.get(
    "/backup/status",
    summary="Listar backups de PostgreSQL disponibles en disco (admin)",
    description="""Lista los archivos `.sql.gz` presentes en el directorio de backups (`BACKUP_DIR`, por defecto `/backups/postgres`), con su tamaño y fecha de modificación, limitado a los 20 más recientes.

    Solo accesible con rol admin. No levanta errores propios: si el directorio no existe, devuelve una lista vacía en vez de fallar.
    """,
    responses=_ADMIN_RESPONSES,
)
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
