import json

from fastapi import APIRouter, Query, Depends, HTTPException, Response
from typing import Optional
from sqlalchemy.orm import Session
from app.core.auth import get_current_user
from app.core.database import get_db
from app.core.source_cache import changed, mark_done
from app.services import sutran_service
from app.services.external_event_service import upsert_event

router = APIRouter(prefix="/sutran", tags=["Sutran"], dependencies=[Depends(get_current_user)])


@router.get(
    "/alertas",
    summary="Alertas de tránsito SUTRAN por estado de vía",
    description="""Lista alertas de tránsito (vías en estado normal, restringido o
interrumpido) a nivel nacional. Intenta primero obtener datos en vivo de la API de SUTRAN
(`sutran_service.fetch_alertas`); cada alerta obtenida se guarda/actualiza (upsert) como evento
genérico en base de datos (fuente `sutran`). Si la consulta en vivo falla o no devuelve nada,
cae de vuelta a los eventos ya almacenados en base de datos, agrupados por el mismo esquema de
buckets. Filtra opcionalmente por rango de fechas. No requiere autenticación.""",
)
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
        # Datos en caché: solo se persiste si cambiaron desde el último guardado exitoso.
        if changed("sutran.upsert", ["alertas"], data):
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
                mark_done("sutran.upsert", ["alertas"], data)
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


@router.get(
    "/comisarias",
    summary="Listar comisarías registradas por SUTRAN",
    description="""Lista las comisarías registradas en la API de SUTRAN, consultada en vivo.
No hay fallback a base de datos: si la consulta falla, devuelve `{"comisarias": []}` con código
200. No requiere autenticación.""",
)
def get_comisarias():
    try:
        return {"comisarias": sutran_service.fetch_comisarias()}
    except Exception:
        return {"comisarias": []}


@router.get(
    "/desprcar",
    summary="Listar puntos de despiste/accidente de carretera (DESPRCAR)",
    description="""Lista los puntos de despiste u otros incidentes de carretera reportados por
SUTRAN (DESPRCAR), consultados en vivo. No hay fallback a base de datos: si la consulta falla,
devuelve `{"desprcar": []}` con código 200. No requiere autenticación.""",
)
def get_desprcar():
    try:
        return {"desprcar": sutran_service.fetch_desprcar()}
    except Exception:
        return {"desprcar": []}


@router.get(
    "/rutas-alternas",
    summary="Rutas alternas de carretera por región",
    description="""Sin `region`, devuelve `{"regiones": [...]}` con los nombres de las regiones que
tienen rutas alternas (sin geometrías). Con `region`, devuelve el GeoJSON (FeatureCollection) de
esa región, consultado en vivo y cacheado; si la consulta falla, devuelve una FeatureCollection
vacía. Una región desconocida da 404. Requiere autenticación.""",
)
def get_rutas_alternas(
    region: Optional[str] = Query(None, description="Región (ver el listado sin `region`)"),
    _user=Depends(get_current_user),
):
    if not region:
        return {"regiones": sutran_service.REGIONES_RUTAS}
    if region not in sutran_service.REGIONES_RUTAS:
        raise HTTPException(status_code=404, detail="Región sin rutas alternas")
    try:
        data = sutran_service.fetch_rutas_alternas(region)
    except Exception:
        data = {"type": "FeatureCollection", "features": []}
    # Se serializa aquí, en el hilo de la ruta: devolver el dict haría que FastAPI lo
    # codificara en el event loop, que es lo que congelaba la API con geometrías grandes (PR-49).
    return Response(content=json.dumps(data, ensure_ascii=False), media_type="application/json")
