from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.database import get_db
from app.core.auth import require_role
from app.models.audit_log import AuditLog
from app.schemas.user import AuditLogListResponse

router = APIRouter(prefix="/audit", tags=["Audit"], dependencies=[Depends(require_role("admin"))])

MAX_LIMIT = 500


@router.get("", response_model=AuditLogListResponse)
def list_logs(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=MAX_LIMIT),
    action: str = None,
    username: str = None,
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if username:
        query = query.filter(AuditLog.username == username)

    total = query.count()
    logs = query.order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()

    return {"logs": logs, "total": total, "page": skip // limit + 1, "page_size": limit}
