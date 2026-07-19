from fastapi import APIRouter, Query, Depends
from typing import Optional
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services import sutran_service
from app.services.external_event_service import upsert_event

router = APIRouter(prefix="/sutran", tags=["Sutran"])


@router.get("/alertas")
def get_alertas(
    desde: Optional[str] = Query(None, description="YYYY-MM-DD"),
    hasta: Optional[str] = Query(None, description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
):
    try:
        data = sutran_service.fetch_alertas()
    except Exception:
        data = None

    sutran_has_date = False
    if data:
        for bucket_key in ("normal", "restringido", "interrumpido"):
            for inc in data.get(bucket_key, []):
                upsert_event(
                    db, source="sutran", external_id=str(inc["id"]),
                    title=f"SUTRAN: {inc.get('evento','')} - {inc.get('nombre_carretera','')}",
                    description=inc.get("afectacion"),
                    status=bucket_key,
                    severity=bucket_key,
                    event_type=inc.get("motivo"),
                    lat=inc.get("latitud"), lng=inc.get("longitud"),
                    location_text=inc.get("afectacion"),
                    region=inc.get("ubigeo"),
                    data=inc,
                )
        try:
            db.commit()
        except Exception:
            db.rollback()

        if desde or hasta:
            filtered = {"normal": [], "restringido": [], "interrumpido": [], "total_alertas": 0}
            for bucket_key in ("normal", "restringido", "interrumpido"):
                for inc in data.get(bucket_key, []):
                    f = inc.get("fecha_evento", "")[:10]
                    if desde and f < desde:
                        continue
                    if hasta and f > hasta:
                        continue
                    filtered[bucket_key].append(inc)
            filtered["total_alertas"] = sum(len(v) for v in [filtered["normal"], filtered["restringido"], filtered["interrumpido"]])
            data = filtered
            sutran_has_date = True

    if not data:
        from app.services.external_event_service import get_events
        try:
            stored = get_events(db, source="sutran", limit=500, desde=desde, hasta=hasta)
        except Exception:
            stored = []
        data = {"normal": [], "restringido": [], "interrumpido": [], "total_alertas": 0}
        for ev in stored:
            bucket = ev.status or "normal"
            if bucket not in data:
                bucket = "normal"
            data[bucket].append({
                "id": ev.external_id, "estado": ev.status, "motivo": ev.event_type,
                "evento": ev.title, "afectacion": ev.location_text,
                "latitud": ev.lat, "longitud": ev.lng,
            })
        data["total_alertas"] = sum(len(v) for k, v in data.items() if isinstance(v, list))
    elif not sutran_has_date and (desde or hasta):
        try:
            stored = get_events(db, source="sutran", limit=500, desde=desde, hasta=hasta)
        except Exception:
            stored = []
        live_ids = {inc["id"] for bucket in ("normal", "restringido", "interrumpido") for inc in data.get(bucket, [])}
        data = {"normal": [], "restringido": [], "interrumpido": [], "total_alertas": 0}
        for ev in stored:
            if ev.external_id in live_ids:
                continue
            bucket = ev.status or "normal"
            if bucket not in data:
                bucket = "normal"
            data[bucket].append({
                "id": ev.external_id, "estado": ev.status, "motivo": ev.event_type,
                "evento": ev.title, "afectacion": ev.location_text,
                "latitud": ev.lat, "longitud": ev.lng,
            })
        data["total_alertas"] = sum(len(v) for k, v in data.items() if isinstance(v, list))

    return data


@router.get("/comisarias")
def get_comisarias():
    try:
        return {"comisarias": sutran_service.fetch_comisarias()}
    except Exception:
        return {"comisarias": []}


@router.get("/desprcar")
def get_desprcar():
    try:
        return {"desprcar": sutran_service.fetch_desprcar()}
    except Exception:
        return {"desprcar": []}


@router.get("/rutas-alternas")
def get_rutas_alternas(region: Optional[str] = None):
    try:
        if region:
            return sutran_service.fetch_rutas_alternas(region)
        return sutran_service.fetch_regiones_rutas()
    except Exception:
        return [] if region else {}
