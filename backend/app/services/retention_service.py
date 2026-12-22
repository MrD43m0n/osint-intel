"""Purga de datos personales vencidos (PR-43).

Borra en lotes `audit_logs` (created_at) y `raw_items` (collected_at) más antiguos que su plazo.
Solo se ejecuta si RETENTION_ENABLED=true; los plazos están en la configuración.
"""
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.raw_item import RawItem
from app.utils.time_utils import utcnow

logger = logging.getLogger(__name__)

BATCH_SIZE = 5000


def _delete_older_than(db: Session, model, column, cutoff) -> int:
    """Borra por lotes para no bloquear la tabla con un DELETE masivo."""
    total = 0
    while True:
        ids = db.execute(
            select(model.id).where(column < cutoff).limit(BATCH_SIZE)
        ).scalars().all()
        if not ids:
            break
        db.query(model).filter(model.id.in_(ids)).delete(synchronize_session=False)
        db.commit()
        total += len(ids)
    return total


def purge_expired(db: Session, now=None) -> dict:
    """Devuelve el número de filas borradas por tabla. Ante error, revierte y relanza."""
    now = now or utcnow()
    try:
        audit_deleted = _delete_older_than(
            db, AuditLog, AuditLog.created_at, now - timedelta(days=settings.AUDIT_LOG_RETENTION_DAYS)
        )
        raw_deleted = _delete_older_than(
            db, RawItem, RawItem.collected_at, now - timedelta(days=settings.RAW_ITEMS_RETENTION_DAYS)
        )
    except Exception:
        db.rollback()
        raise
    logger.info("Retención: audit_logs=%s raw_items=%s borrados", audit_deleted, raw_deleted)
    return {"audit_logs": audit_deleted, "raw_items": raw_deleted}


def run_retention() -> dict:
    """Entrada para el scheduler: abre su propia sesión."""
    from app.core.database import SessionLocal

    db = SessionLocal()
    try:
        return purge_expired(db)
    finally:
        db.close()
