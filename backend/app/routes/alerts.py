from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.utils.time_utils import utcnow

from app.core.database import get_db
from app.core.auth import require_write_role
from app.models.alert import Alert
from app.schemas.alert import AlertOut, AlertListResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"], dependencies=[Depends(require_write_role("analyst"))])

MAX_LIMIT = 500

@router.get(
    "",
    response_model=AlertListResponse,
    summary="Listar alertas generadas (paginado y filtrable)",
    description="""Lista las alertas generadas por el motor de riesgo/correlación, ordenadas de la
más reciente a la más antigua. Por defecto solo devuelve alertas con estado `active`; pasar
`status=None` o cualquier otro valor cambia ese filtro.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_alerts(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0, description="Cantidad de registros a saltar (offset de paginación)"),
    limit: int = Query(100, ge=1, le=MAX_LIMIT, description=f"Cantidad máxima de alertas a devolver (máx. {MAX_LIMIT})"),
    severity: Optional[str] = Query(None, description="Filtra por severidad exacta de la alerta"),
    status: Optional[str] = Query("active", description='Filtra por estado exacto de la alerta (por defecto "active")'),
):
    query = db.query(Alert)

    if severity:
        query = query.filter(Alert.severity == severity)
    if status:
        query = query.filter(Alert.status == status)

    total = query.count()
    alerts = query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()

    return {
        "alerts": alerts,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }

@router.get(
    "/{alert_id}",
    response_model=AlertOut,
    summary="Obtener el detalle de una alerta por id",
    description="""Devuelve el detalle de una alerta puntual.

Requiere estar autenticado (dependencia a nivel de router). Devuelve 404 si no existe una alerta con ese id.""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "Alerta no encontrada"}},
)
def get_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert is None:
        # Antes devolvía None y la validación del response_model daba 500 (PR-61).
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    return alert

@router.patch(
    "/{alert_id}/review",
    summary="Marcar una alerta como revisada",
    description="""Marca una alerta como revisada por un analista (`status="reviewed"`, registra
`reviewed_at`). Requiere estar autenticado (dependencia a nivel de router).

Nota: si no existe una alerta con ese id, actualmente la operación no hace nada y de todas formas
responde `{"status": "ok"}` en vez de levantar un 404 explícito.""",
    responses={401: {"description": "No autenticado"}},
)
def review_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if alert:
        alert.status = "reviewed"
        alert.reviewed_at = utcnow()
        db.commit()
    return {"status": "ok"}
