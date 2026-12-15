from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.cached import cached
from app.models.event import Event

router = APIRouter(prefix="/entities", tags=["Entities"], dependencies=[Depends(get_current_user)])


@cached(ttl=120)
@router.get(
    "",
    summary="Entidades geográficas (ubicaciones) más mencionadas",
    description="""Agrupa los eventos por su campo `location` y devuelve las `limit` ubicaciones
con más menciones, junto con el riesgo promedio (`risk_score`) de sus eventos. Todas se
devuelven con `type: "GPE"` (entidad geopolítica), ya que este endpoint solo agrega por
ubicación, no por tipo de entidad NLP. Si no hay ningún evento con ubicación, devuelve una lista
fija de ejemplo (Lima, Callao) con conteo 0. El resultado se cachea 120 segundos
(`@cached(ttl=120)`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_entities(
    db: Session = Depends(get_db),
    limit: int = Query(12, description="Cantidad máxima de ubicaciones a devolver, ordenadas por número de menciones descendente"),
):
    events = (
        db.query(
            Event.location,
            func.count(Event.id).label("mentions"),
            func.avg(Event.risk_score).label("avg_risk"),
        )
        .filter(Event.location.isnot(None))
        .group_by(Event.location)
        .order_by(desc("mentions"))
        .limit(limit)
        .all()
    )

    entities = []
    for location, mentions, avg_risk in events:
        entities.append({
            "name": location.title() if location else "Unknown",
            "type": "GPE",
            "mentions": mentions,
            "risk_score": round(float(avg_risk), 2),
        })

    if not entities:
        entities = [
            {"name": "Lima", "type": "GPE", "mentions": 0, "risk_score": 0},
            {"name": "Callao", "type": "GPE", "mentions": 0, "risk_score": 0},
        ]

    return {"entities": entities}
