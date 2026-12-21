from app.core.auth import get_current_user
from fastapi import Depends
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.core.source_cache import SourceUnavailable
from app.services import datacrim_service

router = APIRouter(prefix="/datacrim", tags=["Datacrim"], dependencies=[Depends(get_current_user)])

_UNAVAILABLE = {503: {"description": "El ArcGIS de Datacrim (INEI) no responde"}}


def _live(fn, *args, **kwargs):
    """Llama a la fuente y convierte su caída en 503 (antes: 200 con listas vacías o ceros, PR-16)."""
    try:
        return fn(*args, **kwargs)
    except SourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get(
    "/update-info",
    responses=_UNAVAILABLE,
    summary="Fecha de última actualización de Datacrim",
    description="""Devuelve metadata sobre cuándo fue publicada/actualizada por última vez la
capa de datos de criminalidad de Datacrim (INEI). No requiere autenticación. Consulta en vivo
el servicio ArcGIS REST de Datacrim; no hay cacheo ni fallback local.""",
)
def get_update_info():
    return _live(datacrim_service.get_last_update_info)


@router.get(
    "/crime-types",
    summary="Listar tipos de delito disponibles",
    description="""Lista los tipos de delito (`crime_type`) soportados por Datacrim, con la
metadata necesaria para usarlos como filtro en los demás endpoints de este router. No requiere
autenticación.""",
)
def list_crime_types():
    return {"crime_types": datacrim_service.fetch_crime_types_info()}


@router.get(
    "/years",
    responses=_UNAVAILABLE,
    summary="Listar años con datos disponibles",
    description="""Lista los años para los que Datacrim tiene capas de datos publicadas,
verificando en vivo (vía `_fetch_layer_count`) cuáles de las capas candidatas tienen datos.
No requiere autenticación.""",
)
def list_years():
    return {"years": _live(datacrim_service.get_available_years)}


@router.get(
    "/departments",
    summary="Listar departamentos del Perú",
    description="""Lista estática de los departamentos reales del Perú (`REAL_DEPARTMENTS`),
usada como catálogo de filtro para los demás endpoints. No requiere autenticación ni llama a
fuentes externas.""",
)
def list_departments():
    return {"departments": datacrim_service.REAL_DEPARTMENTS}


@router.get(
    "/provinces",
    responses=_UNAVAILABLE,
    summary="Listar provincias con datos de criminalidad",
    description="""Lista las provincias con datos disponibles para un año y tipo de delito dados,
opcionalmente filtradas por departamento. Consulta en vivo el servicio ArcGIS REST de Datacrim.
No requiere autenticación.""",
)
def list_provinces(
    department: Optional[str] = Query(None, description="Filtra por departamento exacto (opcional)"),
    year: int = Query(2024, ge=2016, le=2024, description="Año de los datos (2016-2024)"),
    crime_type: str = Query("robo_agravado", description="Tipo de delito a consultar"),
):
    return {"provinces": _live(datacrim_service.fetch_provinces, department, year, crime_type)}


@router.get(
    "/districts",
    responses=_UNAVAILABLE,
    summary="Listar distritos con datos de criminalidad",
    description="""Lista los distritos con datos disponibles para un año y tipo de delito dados,
opcionalmente filtrados por departamento y/o provincia. Consulta en vivo el servicio ArcGIS REST
de Datacrim. No requiere autenticación.""",
)
def list_districts(
    department: Optional[str] = Query(None, description="Filtra por departamento exacto (opcional)"),
    province: Optional[str] = Query(None, description="Filtra por provincia exacta (opcional)"),
    year: int = Query(2024, ge=2016, le=2024, description="Año de los datos (2016-2024)"),
    crime_type: str = Query("robo_agravado", description="Tipo de delito a consultar"),
):
    return {"districts": _live(datacrim_service.fetch_districts, department, province, year, crime_type)}


@router.get(
    "/heatmap",
    responses=_UNAVAILABLE,
    summary="Puntos georreferenciados de criminalidad para mapa de calor",
    description="""Devuelve puntos individuales de incidencia de criminalidad (lat/lng) para un
año y tipo de delito, filtrables por departamento/provincia/distrito, pensado para alimentar un
mapa de calor en el frontend. Consulta en vivo el servicio ArcGIS REST de Datacrim. No requiere
autenticación.""",
)
def get_heatmap(
    year: int = Query(2024, ge=2016, le=2024, description="Año de los datos (2016-2024)"),
    crime_type: str = Query("robo_agravado", description="Tipo de delito a consultar"),
    department: Optional[str] = Query(None, description="Filtra por departamento exacto (opcional)"),
    province: Optional[str] = Query(None, description="Filtra por provincia exacta (opcional)"),
    district: Optional[str] = Query(None, description="Filtra por distrito exacto (opcional)"),
    max_points: int = Query(1500, ge=100, le=5000, description="Máximo de puntos a devolver (100-5000)"),
):
    try:
        data = datacrim_service.fetch_crime_data(
            year=year,
            crime_type=crime_type,
            department=department,
            province=province,
            district=district,
            max_points=max_points,
        )
    except SourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return data


@router.get(
    "/aggregated",
    responses=_UNAVAILABLE,
    summary="Criminalidad agregada por departamento",
    description="""Devuelve totales de incidencia agregados a nivel de departamento para un año
y tipo de delito dados. Consulta en vivo el servicio ArcGIS REST de Datacrim. No requiere
autenticación.""",
)
def get_aggregated(
    year: int = Query(2024, ge=2016, le=2024, description="Año de los datos (2016-2024)"),
    crime_type: str = Query("robo_agravado", description="Tipo de delito a consultar"),
):
    try:
        data = datacrim_service.fetch_aggregated_by_dept(
            year=year,
            crime_type=crime_type,
        )
    except SourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return data


@router.get(
    "/year-totals",
    responses=_UNAVAILABLE,
    summary="Totales de criminalidad por tipo de delito para un año",
    description="""Devuelve el conteo total de incidencias por cada tipo de delito para el año
indicado. Consulta en vivo el servicio ArcGIS REST de Datacrim. No requiere autenticación.""",
)
def get_year_totals(
    year: int = Query(2024, ge=2016, le=2024, description="Año de los datos (2016-2024)"),
):
    return _live(datacrim_service.fetch_year_totals, year)


@router.get(
    "/multi-year-totals",
    responses=_UNAVAILABLE,
    summary="Totales de criminalidad por año (serie histórica)",
    description="""Devuelve el conteo total de incidencias agregado por año, para construir una
serie histórica. Consulta en vivo el servicio ArcGIS REST de Datacrim para cada año disponible.
No requiere autenticación.""",
)
def get_multi_year_totals():
    return {"years": _live(datacrim_service.fetch_multi_year_totals)}


@router.get(
    "/layer-count",
    responses=_UNAVAILABLE,
    summary="Conteo crudo de una capa ArcGIS de Datacrim",
    description="""Endpoint de bajo nivel/diagnóstico: resuelve el `layer_id` de ArcGIS
correspondiente a un año y tipo de delito y devuelve el conteo de features de esa capa. Si el
tipo de delito o el año no son válidos no lanza error HTTP: devuelve `{"error": "Invalid params",
"count": 0}` con código 200. No requiere autenticación.""",
)
def get_layer_count(
    year: int = Query(2024, description="Año de los datos"),
    crime_type: str = Query("robo_agravado", description="Tipo de delito a consultar"),
):
    crime_index = datacrim_service.CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in datacrim_service.YEAR_GROUP_START:
        return {"error": "Invalid params", "count": 0}
    layer_id = datacrim_service._get_layer_id(year, crime_index)
    count = _live(datacrim_service._fetch_layer_count, layer_id)
    return {"layer_id": layer_id, "count": count}
