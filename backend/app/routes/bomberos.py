from datetime import datetime
from fastapi import APIRouter, Query, Depends
from typing import Optional
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.auth import get_current_user
from app.core.source_cache import changed, mark_done
from app.services import bomberos_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/bomberos", tags=["Bomberos"], dependencies=[Depends(get_current_user)])


@router.get(
    "/incidents",
    summary="Listar incidentes de bomberos (CGBVP)",
    description="""Lista incidentes atendidos por el Cuerpo General de Bomberos Voluntarios del
Perú. Intenta primero obtener datos en vivo haciendo scraping del sitio del CGBVP
(`bomberos_service.fetch_incidents`); cada incidente obtenido se guarda/actualiza (upsert) como
evento genérico en base de datos. Si el scraping falla o no devuelve nada, cae de vuelta a los
eventos ya almacenados en base de datos (fuente `bomberos`). Filtra opcionalmente por rango de
fechas y por presencia de coordenadas. No requiere autenticación.""",
)
def list_incidents(
    criterio: Optional[str] = Query(None, description="Texto de búsqueda/criterio para el scraper del CGBVP"),
    limit: int = Query(200, ge=1, le=500, description="Cantidad máxima de incidentes a devolver (1-500)"),
    min_coords: bool = Query(True, description="Si es true, descarta incidentes sin coordenadas lat/lng"),
    desde: Optional[str] = Query(None, description="YYYY-MM-DD"),
    hasta: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        all_incidents = bomberos_service.fetch_incidents(criterio or "")
    except Exception:
        all_incidents = []

    # Datos en caché: solo se persiste si cambiaron desde el último guardado exitoso.
    upsert_key = [criterio or ""]
    if all_incidents and changed("bomberos.upsert", upsert_key, all_incidents):
        try:
            for inc in all_incidents:
                published = None
                if inc.get("fecha"):
                    try:
                        published = datetime.strptime(inc["fecha"].split(" ")[0], "%d/%m/%Y")
                    except Exception:
                        pass
                upsert_event(
                    db, source="bomberos", external_id=inc["id"],
                    title=f"{inc.get('tipo','')} - {inc.get('direccion','')}",
                    description=inc.get("detalle"),
                    status=inc.get("estado"),
                    event_type=inc.get("tipo"),
                    lat=inc.get("lat"), lng=inc.get("lng"),
                    location_text=f"{inc.get('direccion','')}, {inc.get('distrito','')}",
                    published_at=published,
                    data=inc,
                )
            db.commit()
            mark_done("bomberos.upsert", upsert_key, all_incidents)
        except Exception:
            db.rollback()

    if not all_incidents:
        try:
            stored = get_events(db, source="bomberos", limit=limit, desde=desde, hasta=hasta)
        except Exception:
            stored = []
        all_incidents = [
            {"id": e.external_id, "fecha": str(e.published_at) if e.published_at else "",
             "direccion": e.location_text or "", "distrito": e.district or "",
             "lat": e.lat, "lng": e.lng, "tipo": e.event_type or "",
             "detalle": e.description or "", "estado": e.status or ""}
            for e in stored
        ]

    if desde or hasta:
        filtered_by_date = []
        for inc in all_incidents:
            f = inc.get("fecha", "")
            if not f:
                continue
            try:
                d_str = f[:10]
            except Exception:
                continue
            if desde and d_str < desde:
                continue
            if hasta and d_str > hasta:
                continue
            filtered_by_date.append(inc)
        all_incidents = filtered_by_date

    filtered = [i for i in all_incidents if i["lat"] is not None] if min_coords else all_incidents
    return {
        "incidents": filtered[:limit],
        "total": len(filtered),
        "total_raw": len(all_incidents),
    }


@router.get(
    "/incidents/{num_parte}",
    summary="Detalle de un incidente de bomberos por número de parte",
    description="""Busca un incidente puntual por su número de parte entre los incidentes
obtenidos en vivo del CGBVP y, de encontrarlo, le agrega el resumen de vehículos asignados
(`bomberos_service.fetch_vehicle_summary`). Si el scraping en vivo falla o no incluye ese
incidente, intenta recuperarlo desde el evento ya almacenado en base de datos. No lanza
`HTTPException`: si no se encuentra en ninguna fuente, devuelve `{"error": "Incident not
found"}` con código 200. No requiere autenticación.""",
)
def get_incident_detail(num_parte: str, db: Session = Depends(get_db)):
    try:
        incidents = bomberos_service.fetch_incidents()
        incident = next((i for i in incidents if i["id"] == num_parte), None)
    except Exception:
        incident = None
    if not incident:
        from app.services.external_event_service import get_by_external_id
        ev = get_by_external_id(db, "bomberos", num_parte)
        if ev and ev.data:
            return dict(ev.data)
        return {"error": "Incident not found"}
    vehicles = bomberos_service.fetch_vehicle_summary(num_parte)
    incident["vehiculos"] = vehicles
    return incident


@router.get(
    "/map/{num_parte}",
    summary="Datos de mapa de un incidente de bomberos",
    description="""Devuelve la información geográfica/de mapa del detalle de un incidente del
CGBVP identificado por su número de parte, consultando en vivo al CGBVP. No hay fallback a base
de datos: si la consulta falla, devuelve `{}` con código 200. No requiere autenticación.""",
)
def get_incident_map(num_parte: str):
    try:
        return bomberos_service.fetch_incident_detail_map(num_parte)
    except Exception:
        return {}


@router.get(
    "/vehicle-summary/{num_parte}",
    summary="Resumen de vehículos asignados a un incidente",
    description="""Devuelve el resumen de vehículos (unidades) asignados a un incidente del CGBVP
identificado por su número de parte, consultando en vivo al CGBVP. No hay fallback a base de
datos: si la consulta falla, devuelve `{"vehiculos": []}` con código 200. No requiere
autenticación.""",
)
def get_vehicle_summary(num_parte: str):
    try:
        return {"vehiculos": bomberos_service.fetch_vehicle_summary(num_parte)}
    except Exception:
        return {"vehiculos": []}
