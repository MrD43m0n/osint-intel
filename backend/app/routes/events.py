from datetime import timedelta
from app.utils.time_utils import utcnow

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.event import Event
from app.schemas.event import EventOut, EventListResponse

router = APIRouter(prefix="/events", tags=["Events"], dependencies=[Depends(get_current_user)])

MAX_LIMIT = 500

@router.get(
    "/locations",
    summary="Listar la jerarquía de regiones y distritos conocidos",
    description="""Devuelve el catálogo de regiones del Perú y sus distritos, tal como está
cargado en `app.services.nlp_service.LOCATION_HIERARCHY` (usado por el NLP para geolocalizar
eventos). Pensado para poblar selectores de filtro en el frontend (COP, listado de eventos).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_locations():
    from app.services.nlp_service import LOCATION_HIERARCHY
    regions = []
    for key, data in LOCATION_HIERARCHY.items():
        regions.append({
            "key": key,
            "name": data["region"],
            "districts": [d.title() for d in data["districts"]],
        })
    return {"regions": regions}

@router.get(
    "",
    response_model=EventListResponse,
    summary="Listar eventos detectados (paginado y filtrable)",
    description="""Lista los eventos procesados por el pipeline de correlación/riesgo, ordenados
del más reciente al más antiguo según `last_updated_at`. Soporta filtros combinables por tipo de
evento, nivel de riesgo, ubicación (texto parcial), rango de tiempo relativo, búsqueda libre en
título/resumen/ubicación, y listas de regiones/distritos.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_events(
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0, description="Cantidad de registros a saltar (offset de paginación)"),
    limit: int = Query(100, ge=1, le=MAX_LIMIT, description=f"Cantidad máxima de eventos a devolver (máx. {MAX_LIMIT})"),
    event_type: Optional[str] = Query(None, description='Filtra por tipo de evento; "all" equivale a no filtrar'),
    risk_level: Optional[str] = Query(None, description='Filtra por nivel de riesgo ("bajo", "medio", "alto", "critico"); "all" equivale a no filtrar'),
    location: Optional[str] = Query(None, description='Filtra por coincidencia parcial (LIKE) sobre la ubicación; "all" equivale a no filtrar'),
    time_range: Optional[str] = Query(None, description='Rango de tiempo relativo sobre `last_updated_at`: "1h", "24h", "7d" o "30d"'),
    search: Optional[str] = Query(None, description="Búsqueda libre (case-insensitive) sobre título, resumen y ubicación"),
    regions: Optional[str] = Query(None, description="Lista de regiones separadas por coma para filtrar (coincidencia exacta)"),
    districts: Optional[str] = Query(None, description="Lista de distritos separados por coma para filtrar (coincidencia exacta)"),
):
    query = db.query(Event)

    if event_type and event_type != "all":
        query = query.filter(Event.type == event_type)
    if risk_level and risk_level != "all":
        query = query.filter(Event.risk_level == risk_level)
    if location and location != "all":
        query = query.filter(Event.location.like(f"%{location}%"))
    if time_range:
        hours = {"1h": 1, "24h": 24, "7d": 168, "30d": 720}.get(time_range)
        if hours:
            cutoff = utcnow() - timedelta(hours=hours)
            query = query.filter(Event.last_updated_at >= cutoff)
    if search:
        like = f"%{search}%"
        query = query.filter(
            Event.title.ilike(like) | Event.summary.ilike(like) | Event.location.ilike(like)
        )
    if regions:
        region_list = [r.strip() for r in regions.split(",")]
        query = query.filter(Event.region.in_(region_list))
    if districts:
        district_list = [d.strip() for d in districts.split(",")]
        query = query.filter(Event.district.in_(district_list))

    total = query.count()
    events = query.order_by(Event.last_updated_at.desc()).offset(skip).limit(limit).all()

    return {
        "events": events,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }

@router.get(
    "/{event_id}",
    response_model=EventOut,
    summary="Obtener el detalle de un evento por id",
    description="""Devuelve el detalle de un evento puntual del pipeline de correlación/riesgo.

Requiere estar autenticado (dependencia a nivel de router). Devuelve 404 si no existe un evento con ese id.""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "Evento no encontrado"}},
)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if event is None:
        # Antes devolvía None y la validación del response_model daba 500 (PR-61).
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    return event
