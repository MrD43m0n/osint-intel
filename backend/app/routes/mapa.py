from app.core.auth import get_current_user
from fastapi import Depends
from fastapi import APIRouter, Query
import logging
from app.services import bomberos_service, sismos_service, cnat_service, sutran_service
from app.core.pagination import limit_query, paginate, skip_query
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/mapa", tags=["Mapa"], dependencies=[Depends(get_current_user)])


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


@router.get(
    "/marcadores",
    summary="Marcadores unificados para el mapa (bomberos, sismos, tsunamis, SUTRAN)",
    description="""Agrega en un solo listado los marcadores geolocalizados de 4 fuentes OSINT en paralelo (bomberos, sismos IGP, avisos de tsunami CNAT, alertas de tránsito SUTRAN), consultadas concurrentemente con un `ThreadPoolExecutor` (timeout de 30s por fuente), y aplica filtros combinables por tipo de fuente, región/departamento y rango de fechas.

    No requiere autenticación (solo rate limiting global). No levanta errores propios: si una fuente individual falla o tarda más del timeout, esa fuente se omite del resultado (se loguea un warning) y la respuesta se arma igual con las fuentes restantes, siempre con código 200.
    """,
)
def get_marcadores(
    tipo: str = Query(None, description="Filtrar por tipo de fuente, separado por comas si son varios: bomberos, sismo, tsunami, sutran (sutran expande internamente a sutran-normal/restringido/interrumpido)"),
    region: str = Query(None, description="Filtrar por región/departamento (coincidencia de subcadena, case-insensitive, sobre título/subtítulo/etiqueta/referencia del marcador)"),
    fecha_desde: str = Query(None, description="Fecha mínima en formato ISO (inclusive)"),
    fecha_hasta: str = Query(None, description="Fecha máxima en formato ISO (inclusive, hasta el final del día)"),
    limit: int | None = limit_query(),
    skip: int = skip_query(),
):
    def fetch_bomberos():
        try:
            incidents = bomberos_service.fetch_incidents()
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
            reportes = sismos_service.fetch_reportes()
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
            eventos = cnat_service.fetch_eventos(solo_peru=True)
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
            data = sutran_service.fetch_alertas()
            items = []
            for cat in ("interrumpido", "restringido", "normal"):
                for a in data.get(cat, []):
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
        "marcadores": paginate(filtrados, limit, skip),
        "total": len(filtrados),
        "conteo": {
            "bomberos": sum(1 for m in filtrados if m["tipo"] == "bomberos"),
            "sismos": sum(1 for m in filtrados if m["tipo"] == "sismo"),
            "tsunamis": sum(1 for m in filtrados if m["tipo"] == "tsunami"),
            "sutran": sum(1 for m in filtrados if m["tipo"].startswith("sutran")),
        },
    }
