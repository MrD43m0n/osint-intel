from fastapi import APIRouter, Query
import logging
from app.core.redis_cache import cache as external_cache
from app.services import (
    bomberos_service, cnat_service, militares_service,
    noticias_service, sismos_service, sutran_service,
)
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

logger = logging.getLogger(__name__)


EXTERNAL_CACHE_TTL = 300


def _cached(name, producer):
    data, _ = external_cache.cached_json(f"ext:{name}", EXTERNAL_CACHE_TTL, producer)
    return data or []


def fetch_bomberos_raw():
    return _cached("bomberos", lambda: bomberos_service.fetch_incidents())


def fetch_sismos_raw():
    return _cached("sismos", lambda: sismos_service.fetch_reportes())


def fetch_cnat_raw():
    return _cached("cnat", lambda: cnat_service.fetch_eventos(solo_peru=True))


def fetch_sutran_raw():
    data, _ = external_cache.cached_json(
        "ext:sutran", EXTERNAL_CACHE_TTL, lambda: sutran_service.fetch_alertas()
    )
    return data or {}


def fetch_noticias_raw(desde=None, hasta=None):
    return _cached("noticias", lambda: noticias_service.fetch_noticias(desde=desde, hasta=hasta))


def fetch_militares_raw(desde=None, hasta=None):
    return _cached("militares", lambda: militares_service.fetch_noticias_militares(desde=desde, hasta=hasta))


router = APIRouter(prefix="/mapa", tags=["Mapa"])


def _coincide_region(texto: str, region: str) -> bool:
    if not region or not texto:
        return True
    r = region.lower().strip()
    t = texto.lower()
    return r in t


def _en_rango(fecha: str, desde: str | None, hasta: str | None) -> bool:
    if not fecha:
        return True
    try:
        f = datetime.fromisoformat(fecha)
    except (ValueError, TypeError):
        try:
            f = datetime.strptime(fecha[:10], "%Y-%m-%d")
        except (ValueError, TypeError):
            return True
    if desde:
        try:
            if f < datetime.fromisoformat(desde):
                return False
        except (ValueError, TypeError):
            pass
    if hasta:
        try:
            h = datetime.fromisoformat(hasta)
            # include the whole day
            h = h.replace(hour=23, minute=59, second=59)
            if f > h:
                return False
        except (ValueError, TypeError):
            pass
    return True


@router.get("/marcadores")
def get_marcadores(
    tipo: str = Query(None, description="Filter by source type: bomberos, sismo, tsunami, sutran"),
    region: str = Query(None, description="Filter by region/department"),
    fecha_desde: str = Query(None, description="Start date (ISO format)"),
    fecha_hasta: str = Query(None, description="End date (ISO format)"),
):
    def fetch_bomberos():
        try:
            incidents = fetch_bomberos_raw()
            items = []
            for i in incidents:
                lat = i.get("lat")
                lng = i.get("lng")
                if lat is None or lng is None:
                    continue
                items.append({
                    "id": f"bomberos-{i.get('id','')}",
                    "lat": float(lat),
                    "lng": float(lng),
                    "titulo": i.get("tipo", "") + (" - " + i.get("detalle", "") if i.get("detalle") else ""),
                    "subtitulo": i.get("direccion", "") + (", " + i.get("distrito", "") if i.get("distrito") else ""),
                    "tipo": "bomberos",
                    "etiqueta": i.get("estado", ""),
                    "valor": 0,
                    "referencia": i.get("id", ""),
                    "enlace": "",
                    "fecha": i.get("fecha", ""),
                })
            return items
        except Exception as e:
            logger.debug("Mapa bomberos fetch failed: %s", e)
            return []

    def fetch_sismos():
        try:
            reportes = fetch_sismos_raw()
            items = []
            for r in reportes:
                lat = r.get("latitud")
                lng = r.get("longitud")
                if not lat or not lng:
                    continue
                items.append({
                    "id": f"sismo-{r.get('codigo','')}",
                    "lat": float(lat),
                    "lng": float(lng),
                    "titulo": f"M{r.get('magnitud',0)} - {r.get('referencia','')}",
                    "subtitulo": f"Prof: {r.get('profundidad',0)} km | {r.get('tipomagnitud','')}",
                    "tipo": "sismo",
                    "etiqueta": str(r.get("magnitud", 0)),
                    "valor": r.get("magnitud", 0),
                    "referencia": r.get("codigo", ""),
                    "enlace": r.get("mapa_url", ""),
                    "fecha": r.get("fecha_local", ""),
                })
            return items
        except Exception as e:
            logger.debug("Mapa sismos fetch failed: %s", e)
            return []

    def fetch_cnat():
        try:
            eventos = fetch_cnat_raw()
            items = []
            for e in eventos:
                lat = e.get("latitud")
                lng = e.get("longitud")
                if not lat or not lng:
                    continue
                items.append({
                    "id": f"cnat-{e.get('id','')}",
                    "lat": float(lat),
                    "lng": float(lng),
                    "titulo": f"M{e.get('magnitud',0)} - {e.get('referencia','')}",
                    "subtitulo": e.get("evaluacion", ""),
                    "tipo": "tsunami",
                    "etiqueta": f"M{e.get('magnitud',0)}",
                    "valor": e.get("magnitud", 0),
                    "referencia": e.get("codigo", ""),
                    "enlace": e.get("imagen", ""),
                    "fecha": e.get("fecha", ""),
                })
            return items
        except Exception as e:
            logger.debug("Mapa cnat fetch failed: %s", e)
            return []

    def fetch_sutran():
        try:
            data = fetch_sutran_raw()
            items = []
            for cat in ("interrumpido", "restringido", "normal"):
                for a in (data.get(cat) or []):
                    lat = a.get("latitud")
                    lng = a.get("longitud")
                    if not lat or not lng:
                        continue
                    try:
                        lat_f = float(lat)
                        lng_f = float(lng)
                    except (ValueError, TypeError):
                        continue
                    items.append({
                        "id": f"sutran-{a.get('id','')}",
                        "lat": lat_f,
                        "lng": lng_f,
                        "titulo": a.get("nombre_carretera", ""),
                        "subtitulo": f"{a.get('motivo','')} - {a.get('evento','')}",
                        "tipo": f"sutran-{cat}",
                        "etiqueta": cat,
                        "valor": 0,
                        "referencia": a.get("ubigeo", ""),
                        "enlace": "",
                        "fecha": a.get("fecha_evento", ""),
                    })
            return items
        except Exception as e:
            logger.debug("Mapa sutran fetch failed: %s", e)
            return []

    todos = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = {
            ex.submit(fetch_bomberos): "bomberos",
            ex.submit(fetch_sismos): "sismos",
            ex.submit(fetch_cnat): "cnat",
            ex.submit(fetch_sutran): "sutran",
        }
        for future in as_completed(futures):
            source = futures[future]
            try:
                todos.extend(future.result(timeout=30))
            except Exception as e:
                logger.warning("Mapa source '%s' failed: %s", source, e)

    filtrados = []
    tipos_permitidos = set()
    if tipo:
        for t in tipo.split(","):
            t = t.strip().lower()
            if t == "sutran":
                tipos_permitidos.add("sutran-interrumpido")
                tipos_permitidos.add("sutran-restringido")
                tipos_permitidos.add("sutran-normal")
            else:
                tipos_permitidos.add(t)

    for m in todos:
        if tipos_permitidos and m["tipo"] not in tipos_permitidos:
            continue
        if not _coincide_region(f"{m['titulo']} {m['subtitulo']} {m['etiqueta']} {m['referencia']}", region):
            continue
        if not _en_rango(m["fecha"], fecha_desde, fecha_hasta):
            continue
        filtrados.append(m)

    return {
        "marcadores": filtrados,
        "total": len(filtrados),
        "conteo": {
            "bomberos": sum(1 for m in filtrados if m["tipo"] == "bomberos"),
            "sismos": sum(1 for m in filtrados if m["tipo"] == "sismo"),
            "tsunamis": sum(1 for m in filtrados if m["tipo"] == "tsunami"),
            "sutran": sum(1 for m in filtrados if m["tipo"].startswith("sutran")),
        },
    }
