import requests

from app.core.source_cache import TTL_FAST, source_cached

API_BASE = "https://ultimosismo.igp.gob.pe/api"
TIMEOUT = 15  # CON-7: antes 20 s; un endpoint colgado ya no acumula hilos tanto tiempo.


@source_cached("sismos.year", ttl=TTL_FAST)
def _fetch_year_raw(year: int) -> list:
    """Respuesta cruda del IGP para un año (cacheada: la fuente tarda ~4 s y pesa ~600 KB)."""
    url = f"{API_BASE}/ultimo-sismo/ajaxb/{year}"
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.encoding = "utf-8"
        data = resp.json()
        return data if isinstance(data, list) else []
    except Exception:
        return []


def fetch_reportes(year: int = 0, fecha_desde: str = "", fecha_hasta: str = "") -> list:
    import datetime
    if not year:
        year = datetime.datetime.now().year
    data = _fetch_year_raw(year)
    for item in data:
        _normalize(item)
    if fecha_desde:
        data = [d for d in data if d.get("fecha_local", "") >= fecha_desde]
    if fecha_hasta:
        data = [d for d in data if d.get("fecha_local", "") <= fecha_hasta + "T23:59:59"]
    return data


@source_cached("sismos.ultimo", ttl=TTL_FAST)
def fetch_ultimo_sismo() -> dict:
    url = f"{API_BASE}/ultimo-sismo"
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.encoding = "utf-8"
        data = resp.json()
        if isinstance(data, dict):
            _normalize_ultimo(data)
        return data
    except Exception:
        return {}


def _normalize(item: dict):
    try:
        item["latitud"] = float(item.get("latitud", 0))
    except (TypeError, ValueError):
        item["latitud"] = 0
    try:
        item["longitud"] = float(item.get("longitud", 0))
    except (TypeError, ValueError):
        item["longitud"] = 0
    try:
        item["magnitud"] = float(item.get("magnitud", 0))
    except (TypeError, ValueError):
        item["magnitud"] = 0
    try:
        item["profundidad"] = float(item.get("profundidad", 0))
    except (TypeError, ValueError):
        item["profundidad"] = 0
    item["mapa_url"] = item.get("mapa", "")
    item["informe_url"] = item.get("informe", "")
    item["intensidad"] = item.get("intensidad", "")
    item["codigo"] = item.get("codigo", "")
    item["referencia"] = item.get("referencia", "")
    item["fecha_local"] = item.get("fecha_local", "")
    item["hora_local"] = item.get("hora_local", "")
    item["tipomagnitud"] = item.get("tipomagnitud", "")


def _normalize_ultimo(item: dict):
    try:
        item["latitud"] = float(item.get("latitud", 0))
    except (TypeError, ValueError):
        item["latitud"] = 0
    try:
        item["longitud"] = float(item.get("longitud", 0))
    except (TypeError, ValueError):
        item["longitud"] = 0
    try:
        item["magnitud"] = float(item.get("magnitud", 0))
    except (TypeError, ValueError):
        item["magnitud"] = 0
    try:
        item["profundidad"] = float(item.get("profundidad", 0))
    except (TypeError, ValueError):
        item["profundidad"] = 0
    item["codigo"] = item.get("codigo", "")
    item["referencia"] = item.get("referencia", "")
    item["fecha_hora"] = item.get("fecha_hora", "")
    item["intensidades"] = item.get("intensidades", "")
    item["tipo_evento"] = item.get("tipo_evento", "")
    item["mapa_sismico_url"] = item.get("mapa_sismico_url", "")
    item["mapa_acelerometrico_url"] = item.get("mapa_acelerometrico_url", "")
