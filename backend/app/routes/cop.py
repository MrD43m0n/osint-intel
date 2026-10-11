from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
import uuid

from app.core.database import get_db
from app.core.auth import get_current_user, write_requires_analyst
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
    OperationalTaskCreate, OperationalTaskUpdate, OperationalTaskOut,
    RouteImpactCreate, RouteImpactUpdate, RouteImpactOut,
    RecommendationCreate, RecommendationUpdate,
)
from app.services import cop_service

router = APIRouter(prefix="/c2", tags=["C2 / COP"], dependencies=[Depends(get_current_user), Depends(write_requires_analyst)])
ws_router = APIRouter()


@cached(ttl=30)
@router.get("/kpis", response_model=CopKpiOut)
def get_kpis(db: Session = Depends(get_db)):
    return cop_service.get_cop_kpis(db)


@router.get("/incidents", response_model=IncidentListResponse)
def list_incidents(
    skip: int = Query(0, ge=0),    limit: int = Query(100, ge=1, le=500),
    incident_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    region: Optional[str] = None,
    search: Optional[str] = None,
    time_range: Optional[str] = None,
    min_severity: Optional[str] = None,
    db: Session = Depends(get_db),
):
    incidents, total = cop_service.list_incidents(db, skip, limit, incident_type, severity, status, region, search, time_range, min_severity)
    return {
        "incidents": incidents,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit,
    }


@router.get("/incidents/deleted", response_model=IncidentListResponse)
def list_deleted_incidents(limit: int = 100, db: Session = Depends(get_db)):
    items = cop_service.list_deleted_incidents(db, limit)
    return IncidentListResponse(incidents=items, total=len(items), page=1, page_size=limit)


@router.get("/incidents/{incident_id}", response_model=IncidentDetail)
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


@router.post("/incidents", response_model=IncidentOut, status_code=201)
def create_incident(data: IncidentCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return cop_service.create_incident(data, current_user.username, db)


@router.patch("/incidents/{incident_id}", response_model=IncidentOut)
def update_incident(incident_id: uuid.UUID, data: IncidentUpdateSchema, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.update_incident(incident_id, data, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    return incident


@router.delete("/incidents/{incident_id}", status_code=204)
def delete_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_incident(incident_id, db):
        raise HTTPException(status_code=404, detail="Incidente no encontrado")


@router.post("/incidents/{incident_id}/restore", response_model=IncidentOut)
def restore_incident(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    incident = cop_service.restore_incident(incident_id, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    return incident


@router.post("/incidents/{incident_id}/confirm", response_model=IncidentOut)
def confirm_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.confirm_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.confirm", f"incidents/{incident_id}", f"Incidente {incident_id} confirmado por {current_user.username}")
    return incident


@router.post("/incidents/{incident_id}/discard", response_model=IncidentOut)
def discard_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.discard_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.discard", f"incidents/{incident_id}", f"Incidente {incident_id} descartado por {current_user.username}")
    return incident


@router.post("/incidents/{incident_id}/close", response_model=IncidentOut)
def close_incident(incident_id: uuid.UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    incident = cop_service.close_incident(incident_id, current_user.username, db)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidente no encontrado")
    from app.core.auth import log_audit
    log_audit(db, current_user, "incident.close", f"incidents/{incident_id}", f"Incidente {incident_id} cerrado por {current_user.username}")
    return incident


@router.get("/layers", response_model=list[OperationalLayerOut])
def get_layers(db: Session = Depends(get_db)):
    return cop_service.get_layers(db)


@router.post("/layers", response_model=OperationalLayerOut, status_code=201)
def create_layer(data: OperationalLayerCreate, db: Session = Depends(get_db)):
    try:
        return cop_service.create_layer(data, db)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e))


@router.put("/layers/{layer_id}", response_model=OperationalLayerOut)
def update_layer(layer_id: str, data: OperationalLayerUpdate, db: Session = Depends(get_db)):
    layer = cop_service.update_layer(layer_id, data, db)
    if not layer:
        raise HTTPException(status_code=404, detail="Capa no encontrada")
    return layer


@router.delete("/layers/{layer_id}", status_code=204)
def delete_layer(layer_id: str, db: Session = Depends(get_db)):
    if not cop_service.delete_layer(layer_id, db):
        raise HTTPException(status_code=404, detail="Capa no encontrada")


@router.get("/layers/{layer_id}/items", response_model=list[LayerItemOut])
def list_layer_items(layer_id: str, db: Session = Depends(get_db)):
    return cop_service.list_layer_items(layer_id, db)


@router.post("/layers/{layer_id}/items", response_model=LayerItemOut, status_code=201)
def create_layer_item(layer_id: str, data: LayerItemCreate, db: Session = Depends(get_db)):
    try:
        return cop_service.create_layer_item(layer_id, data, db)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/layers/{layer_id}/items/{item_id}", response_model=LayerItemOut)
def update_layer_item(layer_id: str, item_id: uuid.UUID, data: LayerItemUpdate, db: Session = Depends(get_db)):
    item = cop_service.update_layer_item(layer_id, item_id, data, db)
    if not item:
        raise HTTPException(status_code=404, detail="Item no encontrado")
    return item


@router.delete("/layers/{layer_id}/items/{item_id}", status_code=204)
def delete_layer_item(layer_id: str, item_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_layer_item(layer_id, item_id, db):
        raise HTTPException(status_code=404, detail="Item no encontrado")


@router.get("/resources", response_model=list[OwnUnitOut])
def list_resources(
    unit_type: Optional[str] = None,
    status: Optional[str] = None,
    include_deleted: bool = False,
    db: Session = Depends(get_db),
):
    return cop_service.list_own_units(db, unit_type, status, include_deleted)


@router.post("/resources", response_model=OwnUnitOut, status_code=201)
def create_resource(data: OwnUnitCreate, db: Session = Depends(get_db)):
    return cop_service.create_own_unit(data, db)


@router.patch("/resources/{resource_id}", response_model=OwnUnitOut)
def update_resource(resource_id: uuid.UUID, data: OwnUnitUpdate, db: Session = Depends(get_db)):
    unit = cop_service.update_own_unit(resource_id, data, db)
    if not unit:
        raise HTTPException(status_code=404, detail="Recurso no encontrado")
    return unit


@router.delete("/resources/{resource_id}", status_code=204)
def delete_resource(resource_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_own_unit(resource_id, db):
        raise HTTPException(status_code=404, detail="Recurso no encontrado")


@router.post("/resources/{resource_id}/restore", response_model=OwnUnitOut)
def restore_resource(resource_id: uuid.UUID, db: Session = Depends(get_db)):
    unit = cop_service.restore_own_unit(resource_id, db)
    if not unit:
        raise HTTPException(status_code=404, detail="Recurso no encontrado")
    return unit


@router.get("/tasks", response_model=list[OperationalTaskOut])
def list_tasks(
    incident_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    include_deleted: bool = False,
    db: Session = Depends(get_db),
):
    return cop_service.list_operational_tasks(db, incident_id, status, priority, include_deleted)


@router.post("/tasks", response_model=OperationalTaskOut, status_code=201)
def create_task(data: OperationalTaskCreate, db: Session = Depends(get_db)):
    return cop_service.create_operational_task(data, db)


@router.patch("/tasks/{task_id}", response_model=OperationalTaskOut)
def update_task(task_id: uuid.UUID, data: OperationalTaskUpdate, db: Session = Depends(get_db)):
    task = cop_service.update_operational_task(task_id, data, db)
    if not task:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return task


@router.post("/tasks/{task_id}/complete", response_model=OperationalTaskOut)
def complete_task(task_id: uuid.UUID, db: Session = Depends(get_db)):
    task = cop_service.update_operational_task(
        task_id, OperationalTaskUpdate(status="completada"), db
    )
    if not task:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return task


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_operational_task(task_id, db):
        raise HTTPException(status_code=404, detail="Tarea no encontrada")


@router.post("/tasks/{task_id}/restore", response_model=OperationalTaskOut)
def restore_task(task_id: uuid.UUID, db: Session = Depends(get_db)):
    task = cop_service.restore_operational_task(task_id, db)
    if not task:
        raise HTTPException(status_code=404, detail="Tarea no encontrada")
    return task


@router.get("/recommendations", response_model=list[DecisionRecommendationOut])
def list_all_recommendations(
    incident_id: Optional[uuid.UUID] = None,
    include_deleted: bool = False,
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return cop_service.list_recommendations(
        db, incident_id=incident_id, include_deleted=include_deleted, limit=limit
    )


@router.get("/recommendations/{incident_id}", response_model=list[DecisionRecommendationOut])
def get_recommendations(incident_id: uuid.UUID, db: Session = Depends(get_db)):
    return cop_service.get_recommendations(incident_id, db)


@router.post("/recommendations", response_model=DecisionRecommendationOut, status_code=201)
def create_recommendation(data: RecommendationCreate, db: Session = Depends(get_db)):
    return cop_service.create_recommendation(data, db)


@router.patch("/recommendations/{recommendation_id}", response_model=DecisionRecommendationOut)
def update_recommendation(
    recommendation_id: uuid.UUID,
    data: RecommendationUpdate,
    db: Session = Depends(get_db),
):
    rec = cop_service.update_recommendation(recommendation_id, data, db)
    if not rec:
        raise HTTPException(status_code=404, detail="Recomendacion no encontrada")
    return rec


@router.delete("/recommendations/{recommendation_id}", status_code=204)
def delete_recommendation(recommendation_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_recommendation(recommendation_id, db):
        raise HTTPException(status_code=404, detail="Recomendacion no encontrada")


@router.post("/recommendations/{recommendation_id}/restore", response_model=DecisionRecommendationOut)
def restore_recommendation(recommendation_id: uuid.UUID, db: Session = Depends(get_db)):
    rec = cop_service.restore_recommendation(recommendation_id, db)
    if not rec:
        raise HTTPException(status_code=404, detail="Recomendacion no encontrada")
    return rec


@router.post("/recommendations/{recommendation_id}/dismiss", response_model=DecisionRecommendationOut)
def dismiss_recommendation(
    recommendation_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = cop_service.dismiss_recommendation(recommendation_id, current_user.username, db)
    if not rec:
        raise HTTPException(status_code=404, detail="Recomendación no encontrada")
    return rec


@router.get("/critical-assets", response_model=list[CriticalAssetOut])
def list_critical_assets(
    asset_type: Optional[str] = None,
    region: Optional[str] = None,
    db: Session = Depends(get_db),
):
    return cop_service.list_critical_assets(db, asset_type, region)


@router.post("/critical-assets", response_model=CriticalAssetOut, status_code=201)
def create_critical_asset(data: CriticalAssetCreate, db: Session = Depends(get_db)):
    return cop_service.create_critical_asset(data, db)


@router.put("/critical-assets/{asset_id}", response_model=CriticalAssetOut)
def update_critical_asset(asset_id: uuid.UUID, data: CriticalAssetUpdate, db: Session = Depends(get_db)):
    asset = cop_service.update_critical_asset(asset_id, data, db)
    if not asset:
        raise HTTPException(status_code=404, detail="Activo crítico no encontrado")
    return asset


@router.delete("/critical-assets/{asset_id}", status_code=204)
def delete_critical_asset(asset_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_critical_asset(asset_id, db):
        raise HTTPException(status_code=404, detail="Activo crítico no encontrado")


@router.get("/geofences", response_model=list[GeofenceOut])
def list_geofences(
    geofence_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    return cop_service.list_geofences(db, geofence_type, is_active)


@router.post("/geofences", response_model=GeofenceOut, status_code=201)
def create_geofence(data: GeofenceCreate, db: Session = Depends(get_db)):
    return cop_service.create_geofence(data, db)


@router.put("/geofences/{geofence_id}", response_model=GeofenceOut)
def update_geofence(geofence_id: uuid.UUID, data: GeofenceUpdate, db: Session = Depends(get_db)):
    gf = cop_service.update_geofence(geofence_id, data, db)
    if not gf:
        raise HTTPException(status_code=404, detail="Geocerca no encontrada")
    return gf


@router.delete("/geofences/{geofence_id}", status_code=204)
def delete_geofence(geofence_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_geofence(geofence_id, db):
        raise HTTPException(status_code=404, detail="Geocerca no encontrada")


@router.get("/timeline")
def get_timeline(
    incident_id: Optional[uuid.UUID] = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return cop_service.get_timeline(db, incident_id, limit)


@router.get("/route-impacts", response_model=list[RouteImpactOut])
def get_route_impacts(
    impact_level: Optional[str] = None,
    include_deleted: bool = False,
    db: Session = Depends(get_db),
):
    return cop_service.get_route_impacts(db, impact_level, include_deleted)


@router.post("/route-impacts", response_model=RouteImpactOut, status_code=201)
def create_route_impact(data: RouteImpactCreate, db: Session = Depends(get_db)):
    return cop_service.create_route_impact(data, db)


@router.patch("/route-impacts/{impact_id}", response_model=RouteImpactOut)
def update_route_impact(impact_id: uuid.UUID, data: RouteImpactUpdate, db: Session = Depends(get_db)):
    impact = cop_service.update_route_impact(impact_id, data, db)
    if not impact:
        raise HTTPException(status_code=404, detail="Impacto de ruta no encontrado")
    return impact


@router.delete("/route-impacts/{impact_id}", status_code=204)
def delete_route_impact(impact_id: uuid.UUID, db: Session = Depends(get_db)):
    if not cop_service.delete_route_impact(impact_id, db):
        raise HTTPException(status_code=404, detail="Impacto de ruta no encontrado")


@router.post("/route-impacts/{impact_id}/restore", response_model=RouteImpactOut)
def restore_route_impact(impact_id: uuid.UUID, db: Session = Depends(get_db)):
    impact = cop_service.restore_route_impact(impact_id, db)
    if not impact:
        raise HTTPException(status_code=404, detail="Impacto de ruta no encontrado")
    return impact


@router.post("/snapshot")
def take_snapshot(db: Session = Depends(get_db)):
    snapshot = cop_service.take_snapshot(db)
    return {"id": str(snapshot.id), "created_at": snapshot.created_at.isoformat()}
