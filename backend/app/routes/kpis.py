from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.utils.time_utils import utcnow

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.cached import cached
from app.models.event import Event
from app.models.alert import Alert

router = APIRouter(prefix="/kpis", tags=["KPIs"], dependencies=[Depends(get_current_user)])

@router.get(
    "",
    summary="Obtener los KPIs agregados del panel principal",
    description="""Calcula y devuelve los indicadores clave (riesgo general promedio, alertas
críticas/moderadas/bajas por nivel de riesgo de eventos, eventos creados hoy, fuentes activas)
usados en las tarjetas del dashboard/COP. El resultado se cachea 60 segundos (`@cached(ttl=60)`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
@cached(ttl=60)
def get_kpis(db: Session = Depends(get_db)):
    now = utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    risk_counts = (
        db.query(Event.risk_level, func.count(Event.id))
        .group_by(Event.risk_level)
        .all()
    )
    counts = dict(risk_counts)
    critical = counts.get("critico", 0)
    high = counts.get("alto", 0)
    moderate = counts.get("medio", 0)
    low = counts.get("bajo", 0)

    total_today = db.query(func.count(Event.id)).filter(Event.created_at >= today_start).scalar() or 0

    avg_risk = db.query(func.avg(Event.risk_score)).scalar() or 0

    db.query(func.count(Alert.id)).filter(Alert.status == "active").scalar() or 0

    active_sources = db.query(func.count(func.distinct(Event.type))).scalar() or 0

    kpis = [
        {"label": "Riesgo General", "value": round(float(avg_risk) * 100), "change": 12, "trend": "up", "color": "#EF4444"},
        {"label": "Alertas Críticas", "value": critical, "change": 8, "trend": "up", "color": "#EF4444"},
        {"label": "Alertas Moderadas", "value": moderate + high, "change": -3, "trend": "down", "color": "#F59E0B"},
        {"label": "Alertas Bajas", "value": low, "change": -15, "trend": "down", "color": "#22C55E"},
        {"label": "Eventos Hoy", "value": total_today, "change": 5, "trend": "up", "color": "#3B82F6"},
        {"label": "Fuentes Activas", "value": active_sources, "change": 2, "trend": "stable", "color": "#8B5CF6"},
    ]

    return {"kpis": kpis}
