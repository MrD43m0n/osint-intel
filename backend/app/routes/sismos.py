import logging

from fastapi import APIRouter, Query, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.services import sismos_service
from app.services.external_event_service import get_events
from app.core.pagination import limit_query, paginate, skip_query

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sismos", tags=["Sismos"], dependencies=[Depends(get_current_user)])


@router.get(
    "/reportes",
    summary="Listar reportes sísmicos del IGP",
    description="""Lista reportes de sismos del Instituto Geofísico del Perú (IGP), filtrables
por año y rango de fechas. Intenta primero obtener datos en vivo de la fuente del IGP
(`sismos_service.fetch_reportes`); cada reporte obtenido se guarda/actualiza (upsert) como
evento genérico en base de datos (fuente `sismos`), con severidad derivada de la magnitud
(crítico ≥7, alto ≥5, moderado ≥4, bajo el resto). Si la consulta en vivo falla o no devuelve
nada, cae de vuelta a los eventos ya almacenados en base de datos (sin aplicar el filtro de
fechas sobre el fallback). No requiere autenticación.""",
)
def get_reportes(
    year: int = Query(0, ge=0, le=2100, description="Año a consultar (0 = sin filtrar por año)"),
    fecha_desde: str = Query("", description="YYYY-MM-DD"),
    fecha_hasta: str = Query("", description="YYYY-MM-DD"),
    limit: int | None = limit_query(),
    skip: int = skip_query(),
    db: Session = Depends(get_db),
):
    try:
        reportes = sismos_service.fetch_reportes(year, fecha_desde, fecha_hasta)
    except Exception:
        reportes = []

    if not reportes:
        try:
            stored = get_events(db, source="sismos", limit=500)
        except Exception:
            stored = []
        reportes = [
            {"codigo": e.external_id, "magnitud": e.data.get("magnitud") if e.data else None,
             "referencia": e.location_text, "latitud": e.lat, "longitud": e.lng,
             "fecha_local": str(e.published_at) if e.published_at else "",
             "tipomagnitud": (e.data or {}).get("tipomagnitud", ""),
             "profundidad": (e.data or {}).get("profundidad", "")}
            for e in stored
        ]

    return {"reportes": paginate(reportes, limit, skip)}


@router.get(
    "/ultimo",
    summary="Último sismo reportado por el IGP",
    description="""Devuelve el sismo más reciente reportado por el IGP, consultado en vivo. No
hay fallback a base de datos: si la consulta falla, devuelve `{}` con código 200. No requiere
autenticación.""",
)
def get_ultimo_sismo():
    try:
        return sismos_service.fetch_ultimo_sismo()
    except Exception:
        return {}
