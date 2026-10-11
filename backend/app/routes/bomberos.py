from datetime import datetime
from fastapi import APIRouter, Query, Depends
from typing import Optional
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.redis_cache import cache
from app.services import bomberos_service
from app.services.external_event_service import upsert_event, get_events

router = APIRouter(prefix="/bomberos", tags=["Bomberos"])

CACHE_TTL = 300
SCRAPE_LOCK_TIMEOUT = 90


@router.get("/incidents")
def list_incidents(
    criterio: Optional[str] = None,
    limit: int = Query(200, ge=1, le=500),
    min_coords: bool = Query(True),
    desde: Optional[str] = Query(None, description="YYYY-MM-DD"),
    hasta: Optional[str] = Query(None, description="YYYY-MM-DD"),
    refresh: bool = Query(False, description="Force refresh bypassing cache"),
    db: Session = Depends(get_db),
):
    cache_key = "ext:bomberos" if not criterio else f"ext:bomberos:{criterio}"

    def scrape():
        try:
            return bomberos_service.fetch_incidents(criterio or "")
        except Exception:
            return []

    all_incidents, was_cached = cache.cached_json(
        cache_key, CACHE_TTL, scrape, force=refresh
    )
    all_incidents = all_incidents or []

    if all_incidents:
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
        "cached": was_cached,
        "cache_age_seconds": CACHE_TTL if was_cached else 0,
    }


@router.get("/incidents/{num_parte}")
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


@router.get("/map/{num_parte}")
def get_incident_map(num_parte: str):
    try:
        return bomberos_service.fetch_incident_detail_map(num_parte)
    except Exception:
        return {}


@router.get("/vehicle-summary/{num_parte}")
def get_vehicle_summary(num_parte: str):
    try:
        return {"vehiculos": bomberos_service.fetch_vehicle_summary(num_parte)}
    except Exception:
        return {"vehiculos": []}
