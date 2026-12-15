from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.core.database import get_db
from app.core.auth import require_role
from app.models.audit_log import AuditLog
from app.schemas.user import AuditLogListResponse

router = APIRouter(prefix="/audit", tags=["Audit"], dependencies=[Depends(require_role("admin"))])

MAX_LIMIT = 500


@router.get(
    "",
    response_model=AuditLogListResponse,
    summary="Listar la bitácora de auditoría (paginado y filtrable)",
    description="""Lista los eventos de auditoría (login, registro, cambios de usuario, etc.)
registrados por `app.core.auth.log_audit`, ordenados del más reciente al más antiguo.

Requiere rol `admin`. Permite filtrar opcionalmente por `action` y `username` (coincidencia exacta).""",
    responses={
        401: {"description": "No autenticado"},
        403: {"description": "El usuario autenticado no tiene rol admin"},
    },
)
def list_logs(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0, description="Cantidad de registros a saltar (offset de paginación)"),
    limit: int = Query(100, ge=1, le=MAX_LIMIT, description=f"Cantidad máxima de registros a devolver (máx. {MAX_LIMIT})"),
    action: str = Query(None, description='Filtra por acción exacta, p. ej. "user.login" o "user.delete"'),
    username: str = Query(None, description="Filtra por nombre de usuario exacto que ejecutó la acción"),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if username:
        query = query.filter(AuditLog.username == username)

    total = query.count()
    logs = query.order_by(desc(AuditLog.created_at)).offset(skip).limit(limit).all()

    return {"logs": logs, "total": total, "page": skip // limit + 1, "page_size": limit}
