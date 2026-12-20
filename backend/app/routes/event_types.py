from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.cached import cached
from app.models.event import Event

router = APIRouter(prefix="/event-types", tags=["Event Types"], dependencies=[Depends(get_current_user)])

LABELS = {
    "security": "Seguridad",
    "natural_disaster": "Desastres Naturales",
    "social_event": "Eventos Sociales",
    "organizational_event": "Organizacional",
    "general": "Otros",
}

COLORS = {
    "security": "#EF4444",
    "natural_disaster": "#F59E0B",
    "social_event": "#F97316",
    "organizational_event": "#3B82F6",
    "general": "#6B7280",
}


@router.get(
    "",
    summary="Distribución de eventos por tipo",
    description="""Agrupa todos los eventos almacenados por su campo `type` y devuelve, para cada
tipo, el conteo total junto con una etiqueta legible en español y un color asociado (tablas
`LABELS`/`COLORS` de este módulo; un tipo no listado se muestra con su valor crudo y color gris
por defecto). El resultado se cachea 120 segundos (`@cached(ttl=120)`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
@cached(ttl=120)
def get_event_types(db: Session = Depends(get_db)):
    type_counts = (
        db.query(Event.type, func.count(Event.id))
        .group_by(Event.type)
        .all()
    )

    types = [
        {
            "name": LABELS.get(t, t),
            "value": count,
            "color": COLORS.get(t, "#6B7280"),
        }
        for t, count in type_counts
    ]

    return {"types": types}
