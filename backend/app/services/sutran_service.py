import json
import logging

import requests

from app.core.source_cache import TTL_FAST, TTL_SLOW, source_cached

logger = logging.getLogger(__name__)

# HTTP por decisión: el HTTPS de gis.sutran.gob.pe presenta un certificado autofirmado de un
# firewall (WatchGuard) y la verificación TLS falla. Los datos son públicos, pero por HTTP
# no hay garantía de integridad en tránsito (PR-17).
BASE = "http://gis.sutran.gob.pe/alerta_sutran"
TIMEOUT = 20

MOTIVO_ICONS = {
    "HUMANO": "HUMANO",
    "CLIMATOLOGICO": "CLIMATOLOGICO",
    "ACCIDENTES": "ACCIDENTES",
    "INFRAESTRUCTURA": "INFRAESTRUCTURA",
}

ESTADO_TIPOS = {
    "TRANSITO NORMAL": "normal",
    "TRANSITO RESTRINGIDO": "restringido",
    "TRANSITO INTERRUMPIDO": "interrumpido",
}


def _decode_json(resp: requests.Response) -> dict:
    raw = resp.content
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return json.loads(raw)


@source_cached("sutran.alertas", ttl=TTL_FAST)
def fetch_alertas() -> dict:
    url = f"{BASE}/script_cgm/carga_xlsx.php"
    resp = requests.get(url, params={"tipo": "MAPA"}, timeout=TIMEOUT)
    data = _decode_json(resp)
    result = {
        "normal": [],
        "restringido": [],
        "interrumpido": [],
        "fecha_hora_actualizacion": data.get("fecha_hora_actualizacion", ""),
        "numeros": data.get("numeros", {}),
        "total_alertas": 0,
    }
    for bucket_key in ("normal", "restringido", "interrumpido"):
        items = data.get(bucket_key, [])
        for feat in items:
            props = feat.get("properties", feat)
            geo = feat.get("geometry", None)
            incident = {
                "id": props.get("item"),
                "estado": props.get("estado", ""),
                "motivo": props.get("motivo", ""),
                "evento": props.get("evento", ""),
                "afectacion": props.get("afectacion", ""),
                "nombre_carretera": props.get("nombre_carretera", ""),
                "codigo_via": props.get("codigo_via", ""),
                "ubigeo": props.get("ubigeo", ""),
                "fecha_evento": props.get("fecha_evento", ""),
                "fecha_actualizacion": props.get("fecha_actualizacion", ""),
                "fuente": props.get("fuente", ""),
                "tipo_alerta": props.get("tipo_alerta", ""),
                "visualizacion": props.get("visualizacion_", ""),
                "alerta_activa_24h": props.get("alerta_activa_24_horas", ""),
                "cant_pasajeros": props.get("cant_vehiculos_detenidos_pasajeros", 0),
                "cant_mercancias": props.get("cant_vehiculos_detenidos_mercancias", 0),
                "latitud": float(props.get("latitud", 0)),
                "longitud": float(props.get("longitud", 0)),
                "tipo_estado": bucket_key,
            }
            if geo and geo.get("coordinates"):
                coords = geo["coordinates"]
                if len(coords) >= 2:
                    incident["longitud"] = float(coords[0])
                    incident["latitud"] = float(coords[1])
            result[bucket_key].append(incident)
    result["total_alertas"] = (
        len(result["normal"])
        + len(result["restringido"])
        + len(result["interrumpido"])
    )
    return result


@source_cached("sutran.comisarias", ttl=TTL_SLOW)
def fetch_comisarias() -> list:
    try:
        url = f"{BASE}/script_cgm/comisarias_desprcar.php"
        resp = requests.get(url, params={"tipo": "COMISARIAS"}, timeout=TIMEOUT)
        raw = resp.content
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return json.loads(raw)
    except Exception:
        logger.warning("SUTRAN comisarias no interpretable; se devuelve vacío", exc_info=True)
        return []


@source_cached("sutran.desprcar", ttl=TTL_SLOW)
def fetch_desprcar() -> list:
    try:
        url = f"{BASE}/script_cgm/comisarias_desprcar.php"
        resp = requests.get(url, params={"tipo": "DESPRCAR"}, timeout=TIMEOUT)
        raw = resp.content
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return json.loads(raw)
    except Exception:
        logger.warning("SUTRAN desprcar no interpretable; se devuelve vacío", exc_info=True)
        return []


@source_cached("sutran.rutas_alternas", ttl=TTL_SLOW)
def fetch_rutas_alternas(region: str = "") -> dict:
    try:
        method = "fs_geojson_capa_ruta"
        params = {"method": method}
        if region:
            params["region"] = region
        url = f"{BASE}/php/App_map.php"
        resp = requests.get(
            url,
            params={"data": json.dumps(params)},
            timeout=TIMEOUT,
        )
        raw = resp.content
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return json.loads(raw)
    except Exception:
        logger.warning("SUTRAN rutas alternas no interpretables; se devuelve FeatureCollection vacía", exc_info=True)
        return {"type": "FeatureCollection", "features": []}


@source_cached("sutran.regiones_rutas", ttl=TTL_SLOW)
def fetch_regiones_rutas() -> dict:
    regiones = [
        "Ancash", "Bayovar", "Cajamarca", "Carretera_Central",
        "Dv_Las_Vegas-Tarma-La_Merced_Satipo", "Huancavelica", "Huanuco",
        "Junin-Pasco(Pe-24c)", "La_Cima", "La_Libertad",
        "Lambayeque (Puente Reque)", "Libertadores", "Quebrada_Honda",
        "Rutas_Alternas_Ruta_Pe-24b", "San_Martin", "Tumbes-Piura",
        "Tzomaveni-Puerto Anapati", "Via_Pe-26a", "Via_Pe-3s",
    ]
    result = {}
    for region in regiones:
        data = fetch_rutas_alternas(region)
        features = data.get("features", [])
        if features:
            result[region] = features
    return result
