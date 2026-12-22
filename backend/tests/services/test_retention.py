"""PR-43: la purga borra solo lo que supera su plazo y conserva lo reciente."""
from datetime import datetime, timedelta

from app.core.config import settings
from app.models.audit_log import AuditLog
from app.models.raw_item import RawItem
from app.services.retention_service import purge_expired

NOW = datetime(2026, 12, 22, 12, 0, 0)


def test_purges_only_expired_audit_logs_and_raw_items(db_session):
    old_audit = AuditLog(action="login", created_at=NOW - timedelta(days=settings.AUDIT_LOG_RETENTION_DAYS + 5))
    new_audit = AuditLog(action="login", created_at=NOW - timedelta(days=1))
    old_raw = RawItem(title="viejo", content="c", url="u", source="s",
                      collected_at=NOW - timedelta(days=settings.RAW_ITEMS_RETENTION_DAYS + 5))
    new_raw = RawItem(title="nuevo", content="c", url="u", source="s", collected_at=NOW - timedelta(days=1))
    db_session.add_all([old_audit, new_audit, old_raw, new_raw])
    db_session.flush()
    old_audit_id, new_audit_id = old_audit.id, new_audit.id
    old_raw_id, new_raw_id = old_raw.id, new_raw.id
    ids = (old_audit_id, new_audit_id, old_raw_id, new_raw_id)

    counts = purge_expired(db_session, now=NOW)

    assert counts["audit_logs"] >= 1
    assert counts["raw_items"] >= 1
    remaining_audit = {a.id for a in db_session.query(AuditLog).filter(AuditLog.id.in_(ids)).all()}
    remaining_raw = {r.id for r in db_session.query(RawItem).filter(RawItem.id.in_(ids)).all()}
    assert old_audit_id not in remaining_audit
    assert new_audit_id in remaining_audit
    assert old_raw_id not in remaining_raw
    assert new_raw_id in remaining_raw


def test_nothing_is_deleted_when_everything_is_recent(db_session):
    fresh = AuditLog(action="login", created_at=NOW - timedelta(hours=1))
    db_session.add(fresh)
    db_session.flush()

    purge_expired(db_session, now=NOW)

    assert db_session.query(AuditLog).filter(AuditLog.id == fresh.id).count() == 1


def test_retention_is_disabled_by_default():
    assert settings.RETENTION_ENABLED is False
