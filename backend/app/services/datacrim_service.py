import requests
import time
import unicodedata
from typing import Optional

from app.core.source_cache import TTL_SLOW, SourceUnavailable, source_cached

ARCGIS_BASE = "https://arcgis3.inei.gob.pe:6443/arcgis/rest/services/Datacrim/DATACRIM005_AGS_PUNTOSDELITOS_CIUDADANO/MapServer"

CRIME_TYPES = [
    "robo_agravado",
    "robo_agravado_mano_armada",
    "robo",
    "hurto",
    "hurto_agravado",
    "hurto_vehiculo",
    "asalto_robo_vehiculos",
    "homicidio_calificado",
    "homicidio_arma_fuego",
    "hurto_agravado_casa_habitada",
    "robo_frustrado",
    "robo_agravado_noche_lugar_desolado",
    "microcomercializacion_drogas",
    "hurto_frustrado",
    "estafa_defraudaciones",
]

CRIME_TYPE_NAMES = {
    "robo_agravado": "Robo agravado",
    "robo_agravado_mano_armada": "Robo agravado a mano armada",
    "robo": "Robo",
    "hurto": "Hurto",
    "hurto_agravado": "Hurto agravado",
    "hurto_vehiculo": "Hurto de vehículo",
    "asalto_robo_vehiculos": "Asalto y robo de vehículos",
    "homicidio_calificado": "Homicidio calificado - Asesinato",
    "homicidio_arma_fuego": "Homicidio por arma de fuego",
    "hurto_agravado_casa_habitada": "Hurto agravado en casa habitada",
    "robo_frustrado": "Robo frustrado",
    "robo_agravado_noche_lugar_desolado": "Robo agravado noche/lugar desolado",
    "microcomercializacion_drogas": "Microcomercialización de drogas",
    "hurto_frustrado": "Hurto frustrado",
    "estafa_defraudaciones": "Estafa y otras defraudaciones",
}

CRIME_TYPE_INDEX = {name: i for i, name in enumerate(CRIME_TYPES)}

# Full list of years supported (dynamically filtered at query time)
YEARS = list(range(2016, 2027))

# First sublayer ID for each year group
YEAR_GROUP_START = {year: (year - 2016) * 16 + 11 for year in YEARS}

# Known data boundaries from SIDPOL (MININTER open data)
SIDPOL_START = "2018-01"
SIDPOL_END = "2026-04"
MININTER_PAGE_LAST_UPDATE = "2025-12-30"

# Max layer ID that exists in the service (determined empirically)
MAX_EXISTING_LAYER_ID = 159

DEPARTMENT_MAP = {
    "AMAZONAS": "Amazonas",
    "ANCASH": "Áncash",
    "ÁNCASH": "Áncash",
    "APURIMAC": "Apurímac",
    "APURÍMAC": "Apurímac",
    "AREQUIPA": "Arequipa",
    "AYACUCHO": "Ayacucho",
    "CAJAMARCA": "Cajamarca",
    "CALLAO": "Callao",
    "PROVINCIA CONSTITUCIONAL DEL CALLAO": "Callao",
    "CUSCO": "Cusco",
    "HUANCAVELICA": "Huancavelica",
    "HUANUCO": "Huánuco",
    "HUÁNUCO": "Huánuco",
    "ICA": "Ica",
    "JUNIN": "Junín",
    "JUNÍN": "Junín",
    "LA LIBERTAD": "La Libertad",
    "LAMBAYEQUE": "Lambayeque",
    "LIMA": "Lima (todo)",
    "LIMA METROPOLITANA 1/": "Lima Metropolitana",
    "DEPARTAMENTO DE LIMA 2/": "Lima Provincias",
    "LORETO": "Loreto",
    "MADRE DE DIOS": "Madre de Dios",
    "MOQUEGUA": "Moquegua",
    "PASCO": "Pasco",
    "PIURA": "Piura",
    "PUNO": "Puno",
    "SAN MARTIN": "San Martín",
    "SAN MARTÍN": "San Martín",
    "TACNA": "Tacna",
    "TUMBES": "Tumbes",
    "UCAYALI": "Ucayali",
}

# Actual department names that appear in the data (for dropdown)
REAL_DEPARTMENTS = sorted(set(
    v for k, v in DEPARTMENT_MAP.items()
    if k.strip().upper() not in ("LIMA",)  # exclude synthetic alias keys
))

# Alias groups: parent name maps to list of data-level department names
DEPARTMENT_GROUPS = {
    "Lima Metropolitana": ["Lima Metropolitana"],
    "Lima Provincias": ["Lima Provincias"],
    "Lima (todo)": ["Lima Metropolitana", "Lima Provincias"],
}

# Último dato bueno de Datacrim: 24 h. Con ArcGIS caído se sirve esa copia en vez de 503. Solo cubre
# después de un primer dato correcto; en un arranque sin datos previos sigue siendo 503.
DATACRIM_STALE_FACTOR = 288  # 288 * TTL_SLOW (300 s) = 24 h

# (conexión, lectura) en segundos. Antes 30 s: con el ArcGIS del INEI caído cada capa tardaba 21-30 s.
TIMEOUT = (5, 10)
# Cortacircuitos: tras un timeout o error de conexión no se vuelve a consultar ArcGIS durante este
# tiempo. Sin esto, con la fuente caída cada capa de cada año esperaba su timeout en serie.
# PERF-4: 30 s dejaba pagar el timeout (~5 s) en cada ventana; 120 s lo limita a una vez cada 2 min.
ARCGIS_BREAKER_SECONDS = 120
MAX_RECORDS_PER_QUERY = 1000
REQUEST_DELAY = 0.3

# PR-74: con varios workers cada proceso tiene su copia; el estado abierto se comparte en Redis.
ARCGIS_BREAKER_KEY = "datacrim:arcgis_down"
# Si Redis no responde no se reintenta en cada llamada: cada una pagaría el timeout del socket.
_SHARED_RETRY_SECONDS = 30
_shared_down_until = 0.0
_arcgis_down_until = 0.0


def _shared_client():
    """Cliente Redis compartido entre workers, o None si no está disponible."""
    global _shared_down_until
    if time.monotonic() < _shared_down_until:
        return None
    try:
        from app.core.cached import _get_client
        return _get_client()
    except Exception:
        _shared_down_until = time.monotonic() + _SHARED_RETRY_SECONDS
        return None


def _arcgis_is_down() -> bool:
    if time.monotonic() < _arcgis_down_until:
        return True
    client = _shared_client()
    if client is None:
        return False
    try:
        return bool(client.exists(ARCGIS_BREAKER_KEY))
    except Exception:
        return False


def _mark_arcgis_down() -> None:
    global _arcgis_down_until
    _arcgis_down_until = time.monotonic() + ARCGIS_BREAKER_SECONDS
    client = _shared_client()
    if client is not None:
        try:
            client.set(ARCGIS_BREAKER_KEY, "1", ex=ARCGIS_BREAKER_SECONDS)
        except Exception:
            pass


def _clear_arcgis_breaker() -> None:
    """Reinicia el cortacircuitos local y el compartido (tests y diagnóstico)."""
    global _arcgis_down_until, _shared_down_until
    _arcgis_down_until = 0.0
    _shared_down_until = 0.0
    client = _shared_client()
    if client is not None:
        try:
            client.delete(ARCGIS_BREAKER_KEY)
        except Exception:
            pass


def _require_arcgis() -> None:
    """Corta en seco si el cortacircuitos está abierto.

    Antes los helpers devolvían 0 o [] con la fuente caída, y las rutas respondían 200 con
    "no hay años", "no hay provincias", "0 delitos": datos falsos en vez de un error (PR-16).
    """
    if _arcgis_is_down():
        raise SourceUnavailable("ArcGIS de Datacrim no responde")


def _source_down(exc: Exception) -> SourceUnavailable:
    _mark_arcgis_down()
    return SourceUnavailable(f"ArcGIS de Datacrim no responde: {type(exc).__name__}")


def _get_layer_id(year: int, crime_index: int) -> int:
    return YEAR_GROUP_START[year] + crime_index


def _fetch_layer_count(layer_id: int) -> int:
    if layer_id > MAX_EXISTING_LAYER_ID:
        return 0
    _require_arcgis()
    url = f"{ARCGIS_BASE}/{layer_id}/query"
    params = {"where": "1=1", "returnCountOnly": "true", "f": "json"}
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
    except (requests.Timeout, requests.ConnectionError) as exc:
        raise _source_down(exc) from exc
    try:
        data = r.json()
    except Exception:
        # Respuesta no interpretable de una capa: se trata como capa sin datos, no como caída.
        return 0
    if data.get("error"):
        return 0
    return data.get("count", 0)


def _fetch_layer_page(layer_id: int, offset: int, limit: int, out_fields: str = "NOMBDEP,NOMBPROV,NOMBDIST,x,y,GENERICO,ESPECIFICO,MODALIDAD", where: str = "1=1"):
    url = f"{ARCGIS_BASE}/{layer_id}/query"
    params = {
        "where": where,
        "outFields": out_fields,
        "returnGeometry": "true",
        "f": "json",
        "resultOffset": offset,
        "resultRecordCount": limit,
    }
    _require_arcgis()
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
    except (requests.Timeout, requests.ConnectionError) as exc:
        raise _source_down(exc) from exc
    data = r.json()
    return data.get("features", [])


def _fetch_unique_values(layer_id: int, field: str, where: str = "1=1") -> list[str]:
    """Fetch unique values for a given field from the ArcGIS layer."""
    url = f"{ARCGIS_BASE}/{layer_id}/query"
    params = {
        "where": where,
        "returnGeometry": "false",
        "f": "json",
        "returnDistinctValues": "true",
        "outFields": field,
    }
    _require_arcgis()
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
    except (requests.Timeout, requests.ConnectionError) as exc:
        raise _source_down(exc) from exc
    try:
        data = r.json()
        features = data.get("features", [])
        values = set()
        for f in features:
            val = (f.get("attributes", {}) or {}).get(field, "")
            if val and str(val).strip():
                values.add(str(val).strip())
        return sorted(values)
    except Exception:
        return []


def _normalize(text: str) -> str:
    """Remove accents and normalize for comparison."""
    nfkd = unicodedata.normalize('NFKD', text)
    return nfkd.encode('ascii', 'ignore').decode().upper().strip()


def _canonical_dept(raw_dept: str) -> str:
    """Map raw department name from API to canonical display name."""
    key = raw_dept.strip().upper()
    return DEPARTMENT_MAP.get(key, raw_dept.strip().title())


def _dept_matches_filter(canonical: str, norm_filter: str) -> bool:
    """Check if a canonical department matches a filter (including groups)."""
    if _normalize(canonical) == norm_filter:
        return True
    for group_name, members in DEPARTMENT_GROUPS.items():
        if canonical in members and _normalize(group_name) == norm_filter:
            return True
    return False


def _extract_point(feature):
    attrs = feature.get("attributes", {})
    geo = feature.get("geometry", {})
    raw_dept = (attrs.get("NOMBDEP") or "").strip()
    return {
        "lat": geo.get("y"),
        "lng": geo.get("x"),
        "department": _canonical_dept(raw_dept),
        "raw_department": raw_dept,
        "province": (attrs.get("NOMBPROV") or "").strip(),
        "district": (attrs.get("NOMBDIST") or "").strip(),
        "generic": (attrs.get("GENERICO") or "").strip(),
        "specific": (attrs.get("ESPECIFICO") or "").strip(),
        "modality": (attrs.get("MODALIDAD") or "").strip(),
    }


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_crime_data(
    year: int,
    crime_type: str,
    department: Optional[str] = None,
    province: Optional[str] = None,
    district: Optional[str] = None,
    max_points: int = 2000,
) -> dict:
    crime_index = CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in YEAR_GROUP_START:
        return {"error": "Invalid year or crime type", "points": [], "aggregation": {}}

    layer_id = _get_layer_id(year, crime_index)
    # Con la fuente caída _fetch_layer_count lanza SourceUnavailable (→ 503): un mapa vacío
    # se confundiría con "sin incidencias".
    total = _fetch_layer_count(layer_id)
    if total == 0:
        return {"points": [], "aggregation": {}, "total": 0}

    norm_filter = _normalize(department) if department else None

    points = []
    dept_counts = {}
    offset = 0

    while len(points) < max_points and offset < total:
        features = _fetch_layer_page(layer_id, offset, MAX_RECORDS_PER_QUERY)
        if not features:
            break

        for f in features:
            pt = _extract_point(f)
            if norm_filter and not _dept_matches_filter(pt["department"], norm_filter):
                continue
            if province and _normalize(pt["province"]) != _normalize(province):
                continue
            if district and _normalize(pt["district"]) != _normalize(district):
                continue
            dept_counts[pt["department"]] = dept_counts.get(pt["department"], 0) + 1
            points.append(pt)
            if len(points) >= max_points:
                break

        offset += MAX_RECORDS_PER_QUERY
        time.sleep(REQUEST_DELAY)

    return {
        "points": points,
        "aggregation": dict(sorted(dept_counts.items())),
        "total": total,
        "year": year,
        "crime_type": crime_type,
        "crime_type_name": CRIME_TYPE_NAMES.get(crime_type, crime_type),
    }


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_aggregated_by_dept(
    year: int,
    crime_type: str,
) -> dict:
    crime_index = CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in YEAR_GROUP_START:
        return {"error": "Invalid year or crime type", "departments": []}

    layer_id = _get_layer_id(year, crime_index)
    total = _fetch_layer_count(layer_id)
    if total == 0:
        return {"departments": [], "total": 0}

    dept_counts = {}
    offset = 0

    while offset < total:
        features = _fetch_layer_page(layer_id, offset, MAX_RECORDS_PER_QUERY,
                                      out_fields="NOMBDEP")
        if not features:
            break

        for f in features:
            attrs = f.get("attributes", {})
            raw = (attrs.get("NOMBDEP") or "").strip() or "DESCONOCIDO"
            dept = _canonical_dept(raw)
            dept_counts[dept] = dept_counts.get(dept, 0) + 1

        offset += MAX_RECORDS_PER_QUERY
        time.sleep(REQUEST_DELAY)

    departments = [
        {"name": k, "count": v}
        for k, v in sorted(dept_counts.items(), key=lambda x: -x[1])
    ]

    return {
        "departments": departments,
        "total": total,
        "year": year,
        "crime_type": crime_type,
        "crime_type_name": CRIME_TYPE_NAMES.get(crime_type, crime_type),
    }


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_provinces(department: str | None, year: int = 2024, crime_type: str = "robo_agravado") -> list[str]:
    """Fetch unique provinces for a given department."""
    crime_index = CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in YEAR_GROUP_START:
        return []
    layer_id = _get_layer_id(year, crime_index)
    where = "1=1"
    if department:
        norm_dept = _normalize(department)
        dept_conditions = []
        for raw_name, canonical in DEPARTMENT_MAP.items():
            if _normalize(canonical) == norm_dept:
                dept_conditions.append(f"NOMBDEP = '{raw_name}'")
        if dept_conditions:
            where = "(" + " OR ".join(dept_conditions) + ")"
    return _fetch_unique_values(layer_id, "NOMBPROV", where)


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_districts(department: str | None, province: str | None, year: int = 2024, crime_type: str = "robo_agravado") -> list[str]:
    """Fetch unique districts for a given department and province."""
    crime_index = CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in YEAR_GROUP_START:
        return []
    layer_id = _get_layer_id(year, crime_index)
    conditions = []
    if department:
        norm_dept = _normalize(department)
        dept_conditions = []
        for raw_name, canonical in DEPARTMENT_MAP.items():
            if _normalize(canonical) == norm_dept:
                dept_conditions.append(f"NOMBDEP = '{raw_name}'")
        if dept_conditions:
            conditions.append("(" + " OR ".join(dept_conditions) + ")")
    if province:
        safe_prov = province.replace("'", "''")
        conditions.append(f"NOMBPROV = '{safe_prov}'")
    where = " AND ".join(conditions) if conditions else "1=1"
    return _fetch_unique_values(layer_id, "NOMBDIST", where)


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def get_available_years() -> list[int]:
    """Dynamically detect which years have data by probing layer counts."""
    available = []
    for year in YEARS:
        # probe the first crime type (robo_agravado)
        first_crime = CRIME_TYPES[0]
        crime_index = CRIME_TYPE_INDEX.get(first_crime)
        layer_id = _get_layer_id(year, crime_index)
        if layer_id > MAX_EXISTING_LAYER_ID:
            break
        count = _fetch_layer_count(layer_id)
        if count > 0:
            available.append(year)
        else:
            # Año no disponible aún en el servidor ArcGIS
            pass
    return available


def get_last_update_info() -> dict:
    """Return metadata about data freshness."""
    # Metadatos: con ArcGIS caído se informa en el propio campo y se conservan los datos fijos de
    # SIDPOL/MININTER, en vez de fallar toda la respuesta (PR-16).
    try:
        arcgis_years = get_available_years()
        arcgis_available = True
    except SourceUnavailable:
        arcgis_years = []
        arcgis_available = False
    last_arcgis_year = max(arcgis_years) if arcgis_years else None
    return {
        "arcgis": {
            "available": arcgis_available,
            "available_years": arcgis_years,
            "latest_year": last_arcgis_year,
            "source": "INEI DataCrim - ArcGIS Server",
            "url": ARCGIS_BASE,
        },
        "sidpol": {
            "start": SIDPOL_START,
            "end": SIDPOL_END,
            "source": "MININTER - SIDPOL Open Data",
            "url": "https://www.datosabiertos.gob.pe/dataset/denuncias-policiales-1",
        },
        "mininter_page": {
            "last_update": MININTER_PAGE_LAST_UPDATE,
            "source": "Mapa del Delito Georreferenciado - MININTER",
        },
    }


def fetch_crime_types_info() -> list:
    result = []
    for ct in CRIME_TYPES:
        result.append({
            "id": ct,
            "name": CRIME_TYPE_NAMES.get(ct, ct),
        })
    return result


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_year_totals(year: int) -> dict:
    result = {}
    for ct in CRIME_TYPES:
        crime_index = CRIME_TYPE_INDEX[ct]
        layer_id = _get_layer_id(year, crime_index)
        count = _fetch_layer_count(layer_id)
        result[ct] = count
    return result


@source_cached("datacrim", TTL_SLOW, stale_factor=DATACRIM_STALE_FACTOR)
def fetch_multi_year_totals(years: Optional[list] = None) -> list:
    if years is None:
        years = YEARS
    data = []
    for year in years:
        totals = fetch_year_totals(year)
        grand_total = sum(totals.values())
        data.append({
            "year": year,
            "total": grand_total,
            "crime_types": totals,
        })
    return data
