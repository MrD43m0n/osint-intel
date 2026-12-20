from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
import uuid

from app.core.database import get_db
from app.core.auth import get_current_user, require_write_role
from app.core.cached import cached
from app.models.user import User
from app.schemas.cop import (
    IncidentCreate, IncidentUpdateSchema, IncidentOut, IncidentDetail,
    IncidentListResponse, OperationalLayerOut, OperationalLayerCreate,
    OperationalLayerUpdate, OwnUnitCreate, OwnUnitUpdate,
    OwnUnitOut, DecisionRecommendationOut, CriticalAssetOut,
    CriticalAssetCreate, CriticalAssetUpdate,
    GeofenceCreate, GeofenceUpdate, GeofenceOut, CopKpiOut,
    LayerItemCreate, LayerItemUpdate, LayerItemOut,
)
from app.services import cop_service

# PR-07: los viewer leen el COP; crear, editar o borrar exige rol analyst.
router = APIRouter(prefix="/c2", tags=["C2 / COP"], dependencies=[Depends(require_write_role("analyst"))])
ws_router = APIRouter()


@cached(ttl=30)
@router.get(
    "/kpis",
    response_model=CopKpiOut,
    summary="Obtener los KPIs del módulo C2/COP",
    description="""Calcula y devuelve los indicadores agregados del Common Operating Picture
(incidentes activos, por severidad, recursos propios, etc.) vía `cop_service.get_cop_kpis`. El
resultado se cachea 30 segundos (`@cached(ttl=30)`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_kpis(db: Session = Depends(get_db)):
    return cop_service.get_cop_kpis(db)


@router.get(
    "/incidents",
    response_model=IncidentListResponse,
    summary="Listar incidentes del COP (paginado y filtrable)",
    description="""Lista los incidentes del Common Operating Picture, con filtros combinables por
tipo, severidad, estado, región, búsqueda libre, rango de tiempo y severidad mínima (delegado a
`cop_service.list_incidents`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_incidents(
    skip: int = Query(0, ge=0, description="Cantidad de registros a saltar (offset de paginación)"),
    limit: int = Query(100, ge=1, le=500, description="Cantidad máxima de incidentes a devolver (máx. 500)"),
    incident_type: Optional[str] = Query(None, description="Filtra por tipo de incidente"),
    severity: Optional[str] = Query(None, description="Filtra por severidad exacta"),
    status: Optional[str] = Query(None, description="Filtra por estado exacto del incidente"),
    region: Optional[str] = Query(None, description="Filtra por región"),
    search: Optional[str] = Query(None, description="Búsqueda libre sobre los campos de texto del incidente"),
    time_range: Optional[str] = Query(None, description="Rango de tiempo relativo para filtrar incidentes"),
    min_severity: Optional[str] = Query(None, description="Severidad mínima a incluir"),
    db: Session = Depends(get_db),
):
    incidents, total = cop_service.list_incidents(db, skip, limit, incident_type, severity, status, region, search, time_range, min_severity)
    return {
        "incidents": incidents,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }


@router.get(
    "/incidents/{incident_id}",
    response_model=IncidentDetail,
    summary="Obtener el detalle completo de un incidente",
    description="""Devuelve el detalle de un incidente del COP, incluyendo su timeline de
actualizaciones (hasta 50), fuentes (`IncidentSource`, hasta 100) y evidencia (`IncidentEvidence`,
hasta 100) asociadas.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def get_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    incident = cop_service.get_incident_detail(incident_id, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    updates = cop_service.get_timeline(db, incident_id=incident_id, limit=50)
    sources = []
    evidence = []
    from app.models.cop import IncidentSource, IncidentEvidence
    sources = db.query(IncidentSource).filter(IncidentSource.incident_id == incident_id).limit(100).all()
    evidence = db.query(IncidentEvidence).filter(IncidentEvidence.incident_id == incident_id).limit(100).all()
    return {
        **{c.name: getattr(incident, c.name) for c in incident.__table__.columns},
        "updates": updates,
        "sources": sources,
        "evidence": evidence,
    }


@router.post(
    "/incidents",
    response_model=IncidentOut,
    status_code=201,
    summary="Crear un incidente manualmente",
    description="""Crea un incidente del COP de forma manual (no proveniente del pipeline de
ingesta/correlación), asociándolo al usuario autenticado como creador.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def create_incident(data: IncidentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return cop_service.create_incident(data, current_user.username, db)


@router.patch(
    "/incidents/{incident_id}",
    response_model=IncidentOut,
    summary="Actualizar parcialmente un incidente",
    description="""Actualiza campos de un incidente existente, registrando al usuario autenticado
como autor del cambio.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def update_incident(incident_id: uuid.UUID, data: IncidentUpdateSchema, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.update_incident(incident_id, data, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    return incident


@router.delete(
    "/incidents/{incident_id}",
    status_code=204,
    summary="Eliminar un incidente",
    description="""Elimina permanentemente un incidente del COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def delete_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_incident(incident_id, db):
        raise HTTPException(status_code=404, detail="Incidente no encontrado")


@router.post(
    "/incidents/{incident_id}/confirm",
    response_model=IncidentOut,
    summary="Confirmar un incidente",
    description="""Confirma un incidente (lo saca de estado pendiente/sospechoso), registrando al
usuario autenticado y un evento `incident.confirm` en la bitácora de auditoría.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def confirm_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.confirm_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.confirm", f"incidents/{incident_id}", f"Incidente {incident_id} confirmado por {current_user.username}")
    return incident


@router.post(
    "/incidents/{incident_id}/discard",
    response_model=IncidentOut,
    summary="Descartar un incidente",
    description="""Descarta un incidente (lo marca como falso positivo/no relevante), registrando
al usuario autenticado y un evento `incident.discard` en la bitácora de auditoría.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def discard_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.discard_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.discard", f"incidents/{incident_id}", f"Incidente {incident_id} descartado por {current_user.username}")
    return incident


@router.post(
    "/incidents/{incident_id}/close",
    response_model=IncidentOut,
    summary="Cerrar un incidente",
    description="""Cierra un incidente ya atendido/resuelto, registrando al usuario autenticado y
un evento `incident.close` en la bitácora de auditoría.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un incidente con ese id"}},
)
def close_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.close_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.close", f"incidents/{incident_id}", f"Incidente {incident_id} cerrado por {current_user.username}")
    return incident


@router.get(
    "/layers",
    response_model=list[OperationalLayerOut],
    summary="Listar las capas operacionales del mapa táctico",
    description="""Lista las capas operacionales configurables del mapa táctico del COP (p. ej.
capas de geofencing, activos críticos, rutas).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_layers(db: Session = Depends(get_db)):
    return cop_service.get_layers(db)


@router.post(
    "/layers",
    response_model=OperationalLayerOut,
    status_code=201,
    summary="Crear una capa operacional",
    description="""Crea una nueva capa operacional del mapa táctico.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={
        401: {"description": "No autenticado"},
        409: {"description": "Ya existe una capa que entra en conflicto (p. ej. mismo identificador)"},
    },
)
def create_layer(data: OperationalLayerCreate, db: Session = Depends(get_db)):
    try:
        return cop_service.create_layer(data, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put(
    "/layers/{layer_id}",
    response_model=OperationalLayerOut,
    summary="Actualizar una capa operacional",
    description="""Actualiza una capa operacional existente.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe una capa con ese id"}},
)
def update_layer(layer_id: str, data: OperationalLayerUpdate, db: Session = Depends(get_db)):
    layer = cop_service.update_layer(layer_id, data, db)
    if not layer:
        raise HTTPException(status_code=404, detail="Capa no encontrada")
    return layer


@router.delete(
    "/layers/{layer_id}",
    status_code=204,
    summary="Eliminar una capa operacional",
    description="""Elimina permanentemente una capa operacional del mapa táctico.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe una capa con ese id"}},
)
def delete_layer(layer_id: str, db: Session = Depends(get_db)):
    if not cop_service.delete_layer(layer_id, db):
        raise HTTPException(status_code=404, detail="Capa no encontrada")


@router.get(
    "/layers/{layer_id}/items",
    response_model=list[LayerItemOut],
    summary="Listar los ítems de una capa operacional",
    description="""Lista los ítems (features geoespaciales) que pertenecen a una capa operacional.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_layer_items(layer_id: str, db: Session = Depends(get_db)):
    return cop_service.list_layer_items(layer_id, db)


@router.post(
    "/layers/{layer_id}/items",
    response_model=LayerItemOut,
    status_code=201,
    summary="Crear un ítem dentro de una capa operacional",
    description="""Crea un nuevo ítem (feature geoespacial) dentro de una capa operacional
existente.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={
        401: {"description": "No autenticado"},
        404: {"description": "No existe una capa con ese id"},
    },
)
def create_layer_item(layer_id: str, data: LayerItemCreate, db: Session = Depends(get_db)):
    try:
        return cop_service.create_layer_item(layer_id, data, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put(
    "/layers/{layer_id}/items/{item_id}",
    response_model=LayerItemOut,
    summary="Actualizar un ítem de una capa operacional",
    description="""Actualiza un ítem existente de una capa operacional.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe el ítem (o la capa) indicado"}},
)
def update_layer_item(layer_id: str, item_id: uuid.UUID, data: LayerItemUpdate, db: Session = Depends(get_db)):
    item = cop_service.update_layer_item(layer_id, item_id, data, db)
    if not item:
        raise HTTPException(status_code=404, detail="Item no encontrado")
    return item


@router.delete(
    "/layers/{layer_id}/items/{item_id}",
    status_code=204,
    summary="Eliminar un ítem de una capa operacional",
    description="""Elimina permanentemente un ítem de una capa operacional.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe el ítem (o la capa) indicado"}},
)
def delete_layer_item(layer_id: str, item_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_layer_item(layer_id, item_id, db):
        raise HTTPException(status_code=404, detail="Item no encontrado")


@router.get(
    "/resources",
    response_model=list[OwnUnitOut],
    summary="Listar recursos/unidades propias",
    description="""Lista las unidades/recursos propios (patrulleros, brigadas, etc.) usados para
la gestión de respuesta en el COP, filtrables por tipo y estado.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_resources(
    unit_type: Optional[str] = Query(None, description="Filtra por tipo de unidad"),
    status: Optional[str] = Query(None, description="Filtra por estado exacto de la unidad"),
    db: Session = Depends(get_db),
):
    return cop_service.list_own_units(db, unit_type, status)


@router.post(
    "/resources",
    response_model=OwnUnitOut,
    status_code=201,
    summary="Crear un recurso/unidad propia",
    description="""Registra una nueva unidad/recurso propio disponible para el COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def create_resource(data: OwnUnitCreate, db: Session = Depends(get_db)):
    return cop_service.create_own_unit(data, db)


@router.patch(
    "/resources/{resource_id}",
    response_model=OwnUnitOut,
    summary="Actualizar un recurso/unidad propia",
    description="""Actualiza parcialmente una unidad/recurso propio existente (p. ej. su estado o
posición).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un recurso con ese id"}},
)
def update_resource(resource_id: uuid.UUID, data: OwnUnitUpdate, db: Session = Depends(get_db)):
    unit = cop_service.update_own_unit(resource_id, data, db)
    if not unit:
        raise HTTPException(status_code=404, detail="Recurso no encontrado")
    return unit


@router.get(
    "/recommendations/{incident_id}",
    response_model=list[DecisionRecommendationOut],
    summary="Listar recomendaciones de decisión para un incidente",
    description="""Devuelve las recomendaciones de decisión (sugerencias de respuesta) generadas
para un incidente puntual.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_recommendations(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    return cop_service.get_recommendations(incident_id, db)


@router.post(
    "/recommendations/{recommendation_id}/dismiss",
    response_model=DecisionRecommendationOut,
    summary="Descartar una recomendación de decisión",
    description="""Marca una recomendación de decisión como descartada por el usuario autenticado.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe una recomendación con ese id"}},
)
def dismiss_recommendation(
    recommendation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = cop_service.dismiss_recommendation(recommendation_id, current_user.username, db)
    if not rec:
        raise HTTPException(status_code=404, detail="Recomendación no encontrada")
    return rec


@router.get(
    "/critical-assets",
    response_model=list[CriticalAssetOut],
    summary="Listar activos críticos",
    description="""Lista los activos críticos (infraestructura sensible: hospitales, centrales,
comisarías, etc.) registrados en el COP, filtrables por tipo y región.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_critical_assets(
    asset_type: Optional[str] = Query(None, description="Filtra por tipo de activo crítico"),
    region: Optional[str] = Query(None, description="Filtra por región"),
    db: Session = Depends(get_db),
):
    return cop_service.list_critical_assets(db, asset_type, region)


@router.post(
    "/critical-assets",
    response_model=CriticalAssetOut,
    status_code=201,
    summary="Registrar un activo crítico",
    description="""Registra un nuevo activo crítico en el COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def create_critical_asset(data: CriticalAssetCreate, db: Session = Depends(get_db)):
    return cop_service.create_critical_asset(data, db)


@router.put(
    "/critical-assets/{asset_id}",
    response_model=CriticalAssetOut,
    summary="Actualizar un activo crítico",
    description="""Actualiza un activo crítico existente.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un activo crítico con ese id"}},
)
def update_critical_asset(asset_id: uuid.UUID, data: CriticalAssetUpdate, db: Session = Depends(get_db)):
    asset = cop_service.update_critical_asset(asset_id, data, db)
    if not asset:
        raise HTTPException(status_code=404, detail="Activo crítico no encontrado")
    return asset


@router.delete(
    "/critical-assets/{asset_id}",
    status_code=204,
    summary="Eliminar un activo crítico",
    description="""Elimina permanentemente un activo crítico del COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe un activo crítico con ese id"}},
)
def delete_critical_asset(asset_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_critical_asset(asset_id, db):
        raise HTTPException(status_code=404, detail="Activo crítico no encontrado")


@router.get(
    "/geofences",
    response_model=list[GeofenceOut],
    summary="Listar geocercas",
    description="""Lista las geocercas (zonas de interés/control geoespacial) configuradas en el
COP, filtrables por tipo y si están activas.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def list_geofences(
    geofence_type: Optional[str] = Query(None, description="Filtra por tipo de geocerca"),
    is_active: Optional[bool] = Query(None, description="Filtra por si la geocerca está activa"),
    db: Session = Depends(get_db),
):
    return cop_service.list_geofences(db, geofence_type, is_active)


@router.post(
    "/geofences",
    response_model=GeofenceOut,
    status_code=201,
    summary="Crear una geocerca",
    description="""Crea una nueva geocerca en el COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def create_geofence(data: GeofenceCreate, db: Session = Depends(get_db)):
    return cop_service.create_geofence(data, db)


@router.put(
    "/geofences/{geofence_id}",
    response_model=GeofenceOut,
    summary="Actualizar una geocerca",
    description="""Actualiza una geocerca existente.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe una geocerca con ese id"}},
)
def update_geofence(geofence_id: uuid.UUID, data: GeofenceUpdate, db: Session = Depends(get_db)):
    gf = cop_service.update_geofence(geofence_id, data, db)
    if not gf:
        raise HTTPException(status_code=404, detail="Geocerca no encontrada")
    return gf


@router.delete(
    "/geofences/{geofence_id}",
    status_code=204,
    summary="Eliminar una geocerca",
    description="""Elimina permanentemente una geocerca del COP.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}, 404: {"description": "No existe una geocerca con ese id"}},
)
def delete_geofence(geofence_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_geofence(geofence_id, db):
        raise HTTPException(status_code=404, detail="Geocerca no encontrada")


@router.get(
    "/timeline",
    summary="Obtener la línea de tiempo de eventos/acciones del COP",
    description="""Devuelve el timeline de actualizaciones del COP (global, o filtrado a un
incidente puntual si se indica `incident_id`).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_timeline(
    incident_id: Optional[uuid.UUID] = None,
    limit: int = Query(100, ge=1, le=500, description="Cantidad máxima de entradas a devolver (máx. 500)"),
    db: Session = Depends(get_db),
):
    return cop_service.get_timeline(db, incident_id, limit)


@router.get(
    "/route-impacts",
    summary="Listar impactos sobre rutas/vías",
    description="""Devuelve los impactos registrados sobre rutas/vías de transporte (p. ej. por
incidentes de tránsito SUTRAN u otros eventos), filtrables por nivel de impacto.

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def get_route_impacts(
    impact_level: Optional[str] = Query(None, description="Filtra por nivel de impacto exacto"),
    db: Session = Depends(get_db),
):
    return cop_service.get_route_impacts(db, impact_level)


@router.post(
    "/snapshot",
    summary="Tomar una instantánea (snapshot) del estado actual del COP",
    description="""Crea una instantánea del estado actual del Common Operating Picture (usada,
p. ej., como insumo histórico o para comparar evoluciones de la situación).

Requiere estar autenticado (dependencia a nivel de router).""",
    responses={401: {"description": "No autenticado"}},
)
def take_snapshot(db: Session = Depends(get_db)):
    snapshot = cop_service.take_snapshot(db)
    return {"id": str(snapshot.id), "created_at": snapshot.created_at.isoformat()}
