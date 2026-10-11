import uuid
from datetime import timedelta
from app.utils.time_utils import utcnow
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from app.models.cop import (
    Incident, IncidentUpdate, DecisionRecommendation,
    OwnUnit, CriticalAsset, Geofence, RouteImpact, CopSnapshot,
    OperationalLayer, LayerItem, OperationalTask,
)
from app.schemas.cop import (
    IncidentCreate, IncidentUpdateSchema, OwnUnitCreate, OwnUnitUpdate, GeofenceCreate, GeofenceUpdate,
    OperationalLayerCreate, OperationalLayerUpdate,
    LayerItemCreate, LayerItemUpdate,
    CriticalAssetCreate, CriticalAssetUpdate,
    OperationalTaskCreate, OperationalTaskUpdate,
    RouteImpactCreate, RouteImpactUpdate,
    RecommendationCreate, RecommendationUpdate,
)
from app.services.websocket_manager import ws_manager

INCIDENT_TYPE_RECOMMENDATIONS = {
    "bloqueo_vial": [
        "Validar con SUTRAN el estado de la vía",
        "Verificar rutas alternas disponibles",
        "Notificar a logística y transporte",
        "Monitorear escalamiento social del evento",
        "Evaluar impacto en rutas de evacuación",
    ],
    "sismo": [
        "Verificar magnitud y profundidad con IGP",
        "Revisar infraestructura crítica cercana al epicentro",
        "Activar monitoreo de INDECI para réplicas",
        "Generar alerta para zonas vulnerables",
        "Evaluar necesidad de evacuación preventiva",
    ],
    "incendio": [
        "Revisar cercanía a infraestructura crítica",
        "Verificar estaciones de bomberos más cercanas",
        "Calcular radio de afectación potencial",
        "Priorizar evacuación si aplica",
        "Monitorear calidad del aire en zona afectada",
    ],
    "inundacion": [
        "Activar monitoreo de niveles de agua",
        "Verificar rutas de evacuación disponibles",
        "Notificar a defensa civil (INDECI)",
        "Evaluar damnificados y necesidades de albergue",
        "Monitorear pronóstico meteorológico",
    ],
    "accidente_transito": [
        "Verificar víctimas y solicitar ambulancias",
        "Notificar a bomberos si hay riesgo de incendio",
        "Coordinar desvío de tránsito con SUTRAN",
        "Evaluar impacto en la vía principal",
    ],
    "protesta": [
        "Monitorear redes sociales para escalamiento",
        "Verificar número de manifestantes",
        "Evaluar afectación a vías principales",
        "Coordinar con unidades de diálogo",
        "Monitorear posibles actos de violencia",
    ],
    "criminalidad": [
        "Comparar con histórico de la zona",
        "Revisar patrón temporal del delito",
        "Verificar eventos relacionados",
        "Generar alerta preventiva para la zona",
        "Desplegar unidades si es necesario",
    ],
    "huaico": [
        "Verificar rutas de evacuación",
        "Activar alerta para zonas aguas abajo",
        "Notificar a INDECI y gobierno local",
        "Evaluar daños en infraestructura cercana",
        "Monitorear clima en tiempo real",
    ],
    "accidente_aereo": [
        "Activar protocolo de emergencia aeroportuaria",
        "Notificar a bomberos y ambulancias",
        "Verificar radio de caída y zona de impacto",
        "Coordinar con aeropuerto más cercano",
        "Activar centro de comando de crisis",
    ],
}

SEVERITY_ORDER = {"critico": 0, "alto": 1, "medio": 2, "bajo": 3, "informativo": 4}

def _generate_recommendations(incident: Incident, db: Session) -> list[DecisionRecommendation]:
    recs_data = INCIDENT_TYPE_RECOMMENDATIONS.get(incident.incident_type, [
        "Monitorear evolución del incidente",
        "Verificar fuentes adicionales",
        "Evaluar necesidad de despliegue de unidades",
    ])
    recs = []
    for i, desc in enumerate(recs_data):
        rec = DecisionRecommendation(
            id=uuid.uuid4(),
            incident_id=incident.id,
            trigger_type=incident.incident_type,
            title=f"Recomendación {i + 1}",
            description=desc,
            priority="alta" if i < 2 else "media",
        )
        db.add(rec)
        recs.append(rec)
    db.flush()
    return recs

def _log_update(
    incident_id: uuid.UUID, action: str, description: str,
    operator: Optional[str] = None,
    prev_severity: Optional[str] = None, new_severity: Optional[str] = None,
    prev_status: Optional[str] = None, new_status: Optional[str] = None,
    db: Session | None = None,
):
    if db is None:
        return
    update = IncidentUpdate(
        id=uuid.uuid4(),
        incident_id=incident_id,
        action=action,
        description=description,
        operator=operator,
        previous_severity=prev_severity,
        new_severity=new_severity,
        previous_status=prev_status,
        new_status=new_status,
    )
    db.add(update)

def _broadcast_ws(event_type: str, data: dict):
    try:
        ws_manager.broadcast_sync({"type": event_type, "data": data})
    except Exception:
        pass

def get_cop_kpis(db: Session) -> dict:
    now = utcnow()
    hour_ago = now - timedelta(hours=1)
    return {
        "active_incidents": db.query(Incident).filter(
            Incident.status.in_(["nuevo", "en_evaluacion", "confirmado"])
        ).count(),
        "critical_alerts": db.query(Incident).filter(
            Incident.severity == "critico",
            Incident.status.in_(["nuevo", "en_evaluacion", "confirmado"]),
        ).count(),
        "new_events_last_hour": db.query(Incident).filter(
            Incident.created_at >= hour_ago
        ).count(),
        "affected_routes": db.query(RouteImpact).filter(
            RouteImpact.impact_level.in_(["alto", "medio"])
        ).count(),
        "available_resources": db.query(OwnUnit).filter(
            OwnUnit.status == "disponible"
        ).count(),
        "confirmed_incidents": db.query(Incident).filter(
            Incident.status == "confirmado"
        ).count(),
        "evaluating_incidents": db.query(Incident).filter(
            Incident.status == "en_evaluacion"
        ).count(),
        "active_hotspots": db.query(Incident).filter(
            Incident.severity.in_(["critico", "alto"]),
            Incident.status.in_(["nuevo", "en_evaluacion", "confirmado"]),
        ).count(),
    }

def list_incidents(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    incident_type: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    region: Optional[str] = None,
    search: Optional[str] = None,
    time_range: Optional[str] = None,
    min_severity: Optional[str] = None,
):
    query = db.query(Incident).filter(Incident.deleted_at.is_(None))

    if incident_type:
        query = query.filter(Incident.incident_type == incident_type)
    if severity:
        query = query.filter(Incident.severity == severity)
    if status:
        query = query.filter(Incident.status == status)
    if region:
        query = query.filter(Incident.region == region)
    if search:
        query = query.filter(
            or_(Incident.title.ilike(f"%{search}%"), Incident.description.ilike(f"%{search}%"))
        )
    if min_severity and min_severity in SEVERITY_ORDER:
        max_order = SEVERITY_ORDER[min_severity]
        allowed = [k for k, v in SEVERITY_ORDER.items() if v <= max_order]
        query = query.filter(Incident.severity.in_(allowed))
    if time_range:
        try:
            parts = time_range.split("_")
            if len(parts) == 2 and parts[1] in ("minutes", "hours", "days"):
                val = int(parts[0])
                unit = parts[1]
                delta_map = {"minutes": timedelta(minutes=val), "hours": timedelta(hours=val), "days": timedelta(days=val)}
                query = query.filter(Incident.created_at >= utcnow() - delta_map[unit])
        except (ValueError, KeyError):
            pass

    total = query.count()
    incidents = query.order_by(
        func.array_position(["critico", "alto", "medio", "bajo", "informativo"], Incident.severity)
    ).offset(skip).limit(limit).all()

    return incidents, total

def get_incident_detail(incident_id: uuid.UUID, db: Session) -> Optional[Incident]:
    return db.query(Incident).filter(Incident.id == incident_id).first()


def create_incident(data: IncidentCreate, operator: Optional[str], db: Session) -> Incident:
    incident = Incident(
        id=uuid.uuid4(),
        incident_type=data.incident_type,
        title=data.title,
        description=data.description,
        source_system=data.source_system,
        source_url=data.source_url,
        source_name=data.source_name,
        location_text=data.location_text,
        region=data.region,
        province=data.province,
        district=data.district,
        lat=data.lat,
        lng=data.lng,
        severity=data.severity,
        confidence=data.confidence,
        external_id=data.external_id,
        tags=data.tags,
        evidence_urls=data.evidence_urls,
        status="nuevo",
        created_by=operator,
    )
    db.add(incident)
    db.flush()

    _log_update(incident.id, "creado", "Incidente creado", operator=operator, db=db)
    _generate_recommendations(incident, db)
    db.commit()

    _broadcast_ws("new_incident", {"id": str(incident.id), "incident_type": incident.incident_type, "title": incident.title, "severity": incident.severity})
    return incident

def confirm_incident(incident_id: uuid.UUID, operator: Optional[str], db: Session) -> Optional[Incident]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None
    prev = incident.status
    incident.status = "confirmado"
    incident.confirmed_at = utcnow()
    _log_update(incident.id, "confirmado", "Incidente confirmado por operador", operator=operator, prev_status=prev, new_status="confirmado", db=db)
    db.commit()
    _broadcast_ws("incident_updated", {"id": str(incident.id), "status": "confirmado"})
    return incident

def discard_incident(incident_id: uuid.UUID, operator: Optional[str], db: Session) -> Optional[Incident]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None
    prev = incident.status
    incident.status = "descartado"
    _log_update(incident.id, "descartado", "Incidente descartado por operador", operator=operator, prev_status=prev, new_status="descartado", db=db)
    db.commit()
    _broadcast_ws("incident_updated", {"id": str(incident.id), "status": "descartado"})
    return incident

def delete_incident(incident_id: uuid.UUID, db: Session) -> bool:
    # Borrado logico: antes hacia db.delete() y las ON DELETE CASCADE de
    # cop_incident_updates / evidence / sources se llevaban el historial
    # auditable del incidente. Ahora solo se marca deleted_at y queda
    # restaurable con restore_incident().
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return False
    incident.deleted_at = utcnow()
    db.commit()
    _broadcast_ws("incident_deleted", {"id": str(incident_id)})
    return True

def restore_incident(incident_id: uuid.UUID, db: Session) -> Optional[Incident]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None
    incident.deleted_at = None
    db.commit()
    _broadcast_ws("incident_restored", {"id": str(incident_id)})
    return incident

def list_deleted_incidents(db: Session, limit: int = 100) -> list:
    return (
        db.query(Incident)
        .filter(Incident.deleted_at.isnot(None))
        .order_by(Incident.deleted_at.desc())
        .limit(limit)
        .all()
    )

def close_incident(incident_id: uuid.UUID, operator: Optional[str], db: Session) -> Optional[Incident]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None
    prev = incident.status
    incident.status = "cerrado"
    incident.closed_at = utcnow()
    _log_update(incident.id, "cerrado", "Incidente cerrado", operator=operator, prev_status=prev, new_status="cerrado", db=db)
    db.commit()
    _broadcast_ws("incident_updated", {"id": str(incident.id), "status": "cerrado"})
    return incident

def update_incident(incident_id: uuid.UUID, data: IncidentUpdateSchema, operator: Optional[str], db: Session) -> Optional[Incident]:
    incident = db.query(Incident).filter(Incident.id == incident_id).first()
    if not incident:
        return None
    changes = []
    severity_change = None
    status_change = None

    for field, value in data.model_dump(exclude_none=True).items():
        old_val = getattr(incident, field, None)
        if old_val != value and field in ("title", "description", "severity", "status", "confidence", "operator_notes", "assigned_to", "lat", "lng"):
            setattr(incident, field, value)
            if field == "severity":
                severity_change = (str(old_val) if old_val else None, value)
            if field == "status":
                status_change = (str(old_val) if old_val else None, value)
            changes.append(f"{field}: {old_val} → {value}")

    if changes:
        _log_update(
            incident.id, "actualizado", "; ".join(changes), operator=operator,
            prev_severity=severity_change[0] if severity_change else None,
            new_severity=severity_change[1] if severity_change else None,
            prev_status=status_change[0] if status_change else None,
            new_status=status_change[1] if status_change else None,
            db=db,
        )
    incident.updated_at = utcnow()
    db.commit()
    _broadcast_ws("incident_updated", {"id": str(incident.id), "severity": incident.severity, "status": incident.status})
    return incident

def get_layers(db: Session) -> list:
    layers = db.query(OperationalLayer).order_by(OperationalLayer.order).limit(100).all()
    if not layers:
        _seed_default_layers(db)
        layers = db.query(OperationalLayer).order_by(OperationalLayer.order).limit(100).all()
    return layers

def create_layer(data: OperationalLayerCreate, db: Session) -> OperationalLayer:
    existing = db.query(OperationalLayer).filter(OperationalLayer.id == data.id).first()
    if existing:
        raise ValueError(f"Ya existe una capa con el id '{data.id}'")
    layer = OperationalLayer(**data.model_dump())
    db.add(layer)
    db.commit()
    db.refresh(layer)
    _broadcast_ws("layer_update", {"id": layer.id, "action": "created"})
    return layer

def update_layer(layer_id: str, data: OperationalLayerUpdate, db: Session) -> Optional[OperationalLayer]:
    layer = db.query(OperationalLayer).filter(OperationalLayer.id == layer_id).first()
    if not layer:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(layer, field, value)
    db.commit()
    db.refresh(layer)
    _broadcast_ws("layer_update", {"id": layer.id, "action": "updated"})
    return layer

def delete_layer(layer_id: str, db: Session) -> bool:
    layer = db.query(OperationalLayer).filter(OperationalLayer.id == layer_id).first()
    if not layer:
        return False
    db.delete(layer)
    db.commit()
    _broadcast_ws("layer_update", {"id": layer_id, "action": "deleted"})
    return True

def list_layer_items(layer_id: str, db: Session) -> list:
    return db.query(LayerItem).filter(LayerItem.layer_id == layer_id).order_by(LayerItem.order, LayerItem.name).limit(500).all()

def create_layer_item(layer_id: str, data: LayerItemCreate, db: Session) -> LayerItem:
    layer = db.query(OperationalLayer).filter(OperationalLayer.id == layer_id).first()
    if not layer:
        raise ValueError(f"Capa '{layer_id}' no encontrada")
    item = LayerItem(layer_id=layer_id, **data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def update_layer_item(layer_id: str, item_id: uuid.UUID, data: LayerItemUpdate, db: Session) -> Optional[LayerItem]:
    item = db.query(LayerItem).filter(LayerItem.id == item_id, LayerItem.layer_id == layer_id).first()
    if not item:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    item.updated_at = utcnow()
    db.commit()
    db.refresh(item)
    return item

def delete_layer_item(layer_id: str, item_id: uuid.UUID, db: Session) -> bool:
    item = db.query(LayerItem).filter(LayerItem.id == item_id, LayerItem.layer_id == layer_id).first()
    if not item:
        return False
    db.delete(item)
    db.commit()
    return True

def _seed_default_layers(db: Session):
    from app.models.cop import OperationalLayer
    defaults = [
        ("criminalidad", "Criminalidad", "Robos, extorsión, homicidios y zonas calientes", "security", "Shield", True, 1, None, "circle_marker", {"color": "#EF4444", "fill_color": "#EF4444", "radius": 8}),
        ("vias_sutran", "Vías / SUTRAN", "Bloqueos, accidentes, restricciones y rutas críticas", "transporte", "Route", True, 2, "/api/sutran/alertas", "polyline", {"color": "#F97316", "weight": 4, "opacity": 0.8}),
        ("sismos_igp", "Sismos / IGP", "Epicentro, magnitud y radio de afectación", "desastres", "Activity", True, 3, "/api/sismos/reportes", "circle", {"color": "#EAB308", "fill_color": "#EAB308", "fill_opacity": 0.15, "radius": 5000}),
        ("indeci_emergencias", "INDECI / Emergencias", "Daños, damnificados y alertas de defensa civil", "desastres", "TriangleAlert", True, 4, "/api/cnat/eventos", "marker", {"color": "#EF4444", "icon": "🚨"}),
        ("bomberos", "Bomberos", "Incendios, rescates y materiales peligrosos", "emergencia", "Flame", True, 5, "/api/bomberos/incidents", "marker", {"color": "#EF4444", "icon": "🔥"}),
        ("noticias", "Noticias", "Noticias relevantes georreferenciadas", "inteligencia", "Newspaper", False, 6, "/api/noticias", "marker", {"color": "#8B5CF6", "icon": "📰"}),
        ("redes_sociales", "Redes Sociales", "Rumores, protestas y concentraciones", "inteligencia", "MessageCircle", False, 7, None, "marker", {"color": "#8B5CF6", "icon": "💬"}),
        ("clima", "Clima", "Lluvias, tormentas y riesgo meteorológico", "ambiente", "CloudRain", False, 8, None, "marker", {"color": "#06B6D4", "icon": "🌧️"}),
        ("infraestructura_critica", "Infraestructura Crítica", "Puentes, hospitales, aeropuertos, comisarías", "infraestructura", "Building2", True, 9, None, "marker", {"color": "#3B82F6", "icon": "🏥"}),
        ("unidades_propias", "Unidades Propias", "Patrullas, brigadas, drones y convoyes", "tactico", "Truck", True, 10, None, "marker", {"color": "#10B981", "icon": "🚓"}),
        ("heatmap", "Mapa de Calor", "Densidad de incidentes por zona basada en puntuación de riesgo", "security", "Map", False, 11, None, "heatmap", {"radius": 25, "blur": 15, "gradient": {"0.0": "blue", "0.3": "cyan", "0.5": "lime", "0.7": "yellow", "0.8": "orange", "1.0": "red"}}),
    ]
    for layer_id, name, desc, category, icon, enabled, order, endpoint, render_type, style_config in defaults:
        if not db.query(OperationalLayer).filter(OperationalLayer.id == layer_id).first():
            db.add(OperationalLayer(id=layer_id, name=name, description=desc, category=category, icon=icon, enabled_by_default=enabled, order=order, source_endpoint=endpoint, render_type=render_type, style_config=style_config))
    db.commit()

def list_own_units(db: Session, unit_type: Optional[str] = None, status: Optional[str] = None, include_deleted: bool = False) -> list:
    query = db.query(OwnUnit)
    if not include_deleted:
        query = query.filter(OwnUnit.deleted_at.is_(None))
    if unit_type:
        query = query.filter(OwnUnit.unit_type == unit_type)
    if status:
        query = query.filter(OwnUnit.status == status)
    return query.order_by(OwnUnit.name).limit(500).all()

def create_own_unit(data: OwnUnitCreate, db: Session) -> OwnUnit:
    unit = OwnUnit(id=uuid.uuid4(), **data.model_dump())
    db.add(unit)
    db.commit()
    _broadcast_ws("resource_updated", {"id": str(unit.id), "status": unit.status})
    return unit

def update_own_unit(unit_id: uuid.UUID, data: OwnUnitUpdate, db: Session) -> Optional[OwnUnit]:
    unit = db.query(OwnUnit).filter(OwnUnit.id == unit_id).first()
    if not unit:
        return None
    fields = data.model_dump(exclude_none=True)
    for field, value in fields.items():
        setattr(unit, field, value)
    if data.last_communication is None and any(f in ("status", "lat", "lng") for f in fields):
        unit.last_communication = utcnow()
    db.commit()
    _broadcast_ws("resource_updated", {"id": str(unit.id), "status": unit.status})
    return unit

def delete_own_unit(unit_id: uuid.UUID, db: Session) -> bool:
    unit = db.query(OwnUnit).filter(OwnUnit.id == unit_id).first()
    if not unit:
        return False
    unit.deleted_at = utcnow()
    db.commit()
    _broadcast_ws("resource_deleted", {"id": str(unit.id)})
    return True

def restore_own_unit(unit_id: uuid.UUID, db: Session) -> Optional[OwnUnit]:
    unit = db.query(OwnUnit).filter(OwnUnit.id == unit_id).first()
    if not unit:
        return None
    unit.deleted_at = None
    db.commit()
    _broadcast_ws("resource_updated", {"id": str(unit.id), "status": unit.status})
    return unit

def list_operational_tasks(
    db: Session,
    incident_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    include_deleted: bool = False,
) -> list:
    query = db.query(OperationalTask)
    if not include_deleted:
        query = query.filter(OperationalTask.deleted_at.is_(None))
    if incident_id:
        query = query.filter(OperationalTask.incident_id == str(incident_id))
    if status:
        query = query.filter(OperationalTask.status == status)
    if priority:
        query = query.filter(OperationalTask.priority == priority)
    return query.order_by(OperationalTask.created_at.desc()).limit(500).all()

def _sync_unit_status(db: Session, assigned_to: Optional[str], status: str) -> None:
    if not assigned_to:
        return
    unit = db.query(OwnUnit).filter(
        (OwnUnit.call_sign == assigned_to) | (OwnUnit.name == assigned_to)
    ).first()
    if unit:
        unit.status = status
        unit.last_communication = utcnow()

def create_operational_task(data: OperationalTaskCreate, db: Session) -> OperationalTask:
    task = OperationalTask(id=uuid.uuid4(), **data.model_dump())
    db.add(task)
    if data.assigned_to and data.status == "pendiente":
        _sync_unit_status(db, data.assigned_to, "asignado")
    db.commit()
    _broadcast_ws("task_created", {"id": str(task.id), "title": task.title})
    return task

def update_operational_task(task_id: uuid.UUID, data: OperationalTaskUpdate, db: Session) -> Optional[OperationalTask]:
    task = db.query(OperationalTask).filter(OperationalTask.id == task_id).first()
    if not task:
        return None
    previous_assignee = task.assigned_to
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(task, field, value)
    if task.status in ("completada", "cancelada") and not task.completed_at:
        task.completed_at = utcnow()
    if task.status in ("completada", "cancelada"):
        _sync_unit_status(db, task.assigned_to, "disponible")
    elif task.assigned_to and task.status == "pendiente":
        _sync_unit_status(db, task.assigned_to, "asignado")
    if data.assigned_to and data.assigned_to != previous_assignee:
        _sync_unit_status(db, previous_assignee, "disponible")
    db.commit()
    _broadcast_ws("task_updated", {"id": str(task.id), "status": task.status})
    return task

def delete_operational_task(task_id: uuid.UUID, db: Session) -> bool:
    task = db.query(OperationalTask).filter(OperationalTask.id == task_id).first()
    if not task:
        return False
    task.deleted_at = utcnow()
    db.commit()
    _broadcast_ws("task_deleted", {"id": str(task.id)})
    return True

def restore_operational_task(task_id: uuid.UUID, db: Session) -> Optional[OperationalTask]:
    task = db.query(OperationalTask).filter(OperationalTask.id == task_id).first()
    if not task:
        return None
    task.deleted_at = None
    db.commit()
    _broadcast_ws("task_updated", {"id": str(task.id), "status": task.status})
    return task

def list_recommendations(
    db: Session,
    incident_id: Optional[uuid.UUID] = None,
    include_deleted: bool = False,
    limit: int = 200,
) -> list[DecisionRecommendation]:
    query = db.query(DecisionRecommendation)
    if incident_id is not None:
        query = query.filter(DecisionRecommendation.incident_id == incident_id)
    if not include_deleted:
        query = query.filter(DecisionRecommendation.deleted_at.is_(None))
    return query.order_by(DecisionRecommendation.created_at.desc()).limit(limit).all()


def get_recommendations(incident_id: uuid.UUID, db: Session, include_deleted: bool = False) -> list[DecisionRecommendation]:
    query = db.query(DecisionRecommendation).filter(
        DecisionRecommendation.incident_id == incident_id
    )
    if not include_deleted:
        query = query.filter(DecisionRecommendation.deleted_at.is_(None))
    return query.order_by(
        func.array_position(["alta", "media", "baja"], DecisionRecommendation.priority)
    ).limit(50).all()

def create_recommendation(data: RecommendationCreate, db: Session) -> DecisionRecommendation:
    rec = DecisionRecommendation(id=uuid.uuid4(), **data.model_dump())
    db.add(rec)
    db.commit()
    _broadcast_ws("recommendation_created", {"id": str(rec.id)})
    return rec

def update_recommendation(recommendation_id: uuid.UUID, data: RecommendationUpdate, db: Session) -> Optional[DecisionRecommendation]:
    rec = db.query(DecisionRecommendation).filter(
        DecisionRecommendation.id == recommendation_id
    ).first()
    if not rec:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(rec, field, value)
    db.commit()
    _broadcast_ws("recommendation_updated", {"id": str(rec.id)})
    return rec

def delete_recommendation(recommendation_id: uuid.UUID, db: Session) -> bool:
    rec = db.query(DecisionRecommendation).filter(
        DecisionRecommendation.id == recommendation_id
    ).first()
    if not rec:
        return False
    rec.deleted_at = utcnow()
    db.commit()
    _broadcast_ws("recommendation_deleted", {"id": str(rec.id)})
    return True

def restore_recommendation(recommendation_id: uuid.UUID, db: Session) -> Optional[DecisionRecommendation]:
    rec = db.query(DecisionRecommendation).filter(
        DecisionRecommendation.id == recommendation_id
    ).first()
    if not rec:
        return None
    rec.deleted_at = None
    db.commit()
    _broadcast_ws("recommendation_updated", {"id": str(rec.id)})
    return rec

def dismiss_recommendation(recommendation_id: uuid.UUID, username: str, db: Session) -> Optional[DecisionRecommendation]:
    rec = db.query(DecisionRecommendation).filter(
        DecisionRecommendation.id == recommendation_id
    ).first()
    if not rec:
        return None
    rec.is_applied = True
    rec.applied_by = username
    rec.applied_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec

def list_critical_assets(db: Session, asset_type: Optional[str] = None, region: Optional[str] = None) -> list:
    query = db.query(CriticalAsset).filter(CriticalAsset.deleted_at.is_(None))
    if asset_type:
        query = query.filter(CriticalAsset.asset_type == asset_type)
    if region:
        query = query.filter(CriticalAsset.region == region)
    return query.order_by(CriticalAsset.name).limit(500).all()

def create_critical_asset(data: "CriticalAssetCreate", db: Session) -> CriticalAsset:
    asset = CriticalAsset(id=uuid.uuid4(), **data.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset

def update_critical_asset(asset_id: uuid.UUID, data: "CriticalAssetUpdate", db: Session) -> Optional[CriticalAsset]:
    asset = db.query(CriticalAsset).filter(CriticalAsset.id == asset_id).first()
    if not asset:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(asset, field, value)
    db.commit()
    db.refresh(asset)
    return asset

def delete_critical_asset(asset_id: uuid.UUID, db: Session) -> bool:
    asset = db.query(CriticalAsset).filter(CriticalAsset.id == asset_id).first()
    if not asset:
        return False
    asset.deleted_at = utcnow()
    db.commit()
    return True

def restore_critical_asset(asset_id: uuid.UUID, db: Session) -> Optional[CriticalAsset]:
    asset = db.query(CriticalAsset).filter(CriticalAsset.id == asset_id).first()
    if not asset:
        return None
    asset.deleted_at = None
    db.commit()
    return asset

def list_geofences(db: Session, geofence_type: Optional[str] = None, is_active: Optional[bool] = None) -> list:
    query = db.query(Geofence)
    if geofence_type:
        query = query.filter(Geofence.geofence_type == geofence_type)
    if is_active is not None:
        query = query.filter(Geofence.is_active == is_active)
    return query.order_by(Geofence.name).limit(200).all()

def create_geofence(data: GeofenceCreate, db: Session) -> Geofence:
    gf = Geofence(id=uuid.uuid4(), **data.model_dump())
    db.add(gf)
    db.commit()
    db.refresh(gf)
    _broadcast_ws("geofence_update", {"id": str(gf.id), "action": "created"})
    return gf

def update_geofence(geofence_id: uuid.UUID, data: GeofenceUpdate, db: Session) -> Optional[Geofence]:
    gf = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not gf:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(gf, field, value)
    db.commit()
    db.refresh(gf)
    _broadcast_ws("geofence_update", {"id": str(gf.id), "action": "updated"})
    return gf

def delete_geofence(geofence_id: uuid.UUID, db: Session) -> bool:
    gf = db.query(Geofence).filter(Geofence.id == geofence_id).first()
    if not gf:
        return False
    db.delete(gf)
    db.commit()
    _broadcast_ws("geofence_update", {"id": str(geofence_id), "action": "deleted"})
    return True

def get_timeline(db: Session, incident_id: Optional[uuid.UUID] = None, limit: int = 100) -> list:
    query = db.query(IncidentUpdate).order_by(IncidentUpdate.created_at.desc())
    if incident_id:
        query = query.filter(IncidentUpdate.incident_id == incident_id)
    return query.limit(limit).all()

def get_route_impacts(db: Session, impact_level: Optional[str] = None, include_deleted: bool = False) -> list[RouteImpact]:
    query = db.query(RouteImpact)
    if not include_deleted:
        query = query.filter(RouteImpact.deleted_at.is_(None))
    if impact_level:
        query = query.filter(RouteImpact.impact_level == impact_level)
    return query.order_by(
        func.array_position(["alto", "medio", "bajo", "sin_impacto"], RouteImpact.impact_level)
    ).limit(500).all()

def create_route_impact(data: RouteImpactCreate, db: Session) -> RouteImpact:
    impact = RouteImpact(id=uuid.uuid4(), **data.model_dump())
    db.add(impact)
    db.commit()
    _broadcast_ws("route_impact_created", {"id": str(impact.id)})
    return impact

def update_route_impact(impact_id: uuid.UUID, data: RouteImpactUpdate, db: Session) -> Optional[RouteImpact]:
    impact = db.query(RouteImpact).filter(RouteImpact.id == impact_id).first()
    if not impact:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(impact, field, value)
    db.commit()
    _broadcast_ws("route_impact_updated", {"id": str(impact.id)})
    return impact

def delete_route_impact(impact_id: uuid.UUID, db: Session) -> bool:
    impact = db.query(RouteImpact).filter(RouteImpact.id == impact_id).first()
    if not impact:
        return False
    impact.deleted_at = utcnow()
    db.commit()
    _broadcast_ws("route_impact_deleted", {"id": str(impact.id)})
    return True

def restore_route_impact(impact_id: uuid.UUID, db: Session) -> Optional[RouteImpact]:
    impact = db.query(RouteImpact).filter(RouteImpact.id == impact_id).first()
    if not impact:
        return None
    impact.deleted_at = None
    db.commit()
    _broadcast_ws("route_impact_updated", {"id": str(impact.id)})
    return impact

def take_snapshot(db: Session) -> CopSnapshot:
    kpis = get_cop_kpis(db)
    snapshot = CopSnapshot(
        id=uuid.uuid4(),
        snapshot_type="manual",
        data=kpis,
        incident_count=kpis["active_incidents"],
        critical_count=kpis["critical_alerts"],
        resource_count=kpis["available_resources"],
    )
    db.add(snapshot)
    db.commit()
    return snapshot
