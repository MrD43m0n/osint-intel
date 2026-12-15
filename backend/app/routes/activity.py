from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from datetime import timedelta
from app.utils.time_utils import utcnow

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.event import Event
from app.models.alert import Alert

router = APIRouter(prefix="/activity", tags=["Activity"], dependencies=[Depends(get_current_user)])


@router.get(
    "",
    summary="Serie horaria de eventos y alertas recientes",
    description="""Devuelve, para cada una de las últimas `hours` horas, el conteo de eventos y
de alertas creados en esa hora (agrupado con `date_trunc('hour', ...)` sobre `created_at`). Las
horas sin eventos/alertas aparecen con conteo 0 (no se omiten).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_activity_data(
    db: Session = Depends(get_db),
    hours: int = Query(24, description="Cantidad de horas hacia atrás a incluir en la serie, contando la hora actual"),
):
    now = utcnow()
    cutoff = now - timedelta(hours=hours)

    event_hours = (
        db.query(
            func.date_trunc("hour", Event.created_at).label("hour"),
            func.count(Event.id).label("cnt"),
        )
        .filter(Event.created_at >= cutoff)
        .group_by(text("hour"))
        .order_by(text("hour"))
        .all()
    )

    alert_hours = (
        db.query(
            func.date_trunc("hour", Alert.created_at).label("hour"),
            func.count(Alert.id).label("cnt"),
        )
        .filter(Alert.created_at >= cutoff)
        .group_by(text("hour"))
        .order_by(text("hour"))
        .all()
    )

    event_map = {row.hour.strftime("%H:00"): row.cnt for row in event_hours}
    alert_map = {row.hour.strftime("%H:00"): row.cnt for row in alert_hours}

    data = []
    for h in range(hours - 1, -1, -1):
        hour_label = (now - timedelta(hours=h)).strftime("%H:00")
        data.append(
            {
                "hour": hour_label,
                "events": event_map.get(hour_label, 0),
                "alerts": alert_map.get(hour_label, 0),
            }
        )

    return {"activity": data}
