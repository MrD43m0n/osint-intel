import uuid
import logging
import random
from datetime import timedelta
from sqlalchemy.orm import Session
from app.utils.time_utils import utcnow
from app.models.cop import OwnUnit, CriticalAsset, RouteImpact, Incident, IncidentSource
from app.models.event import Event
from app.models.c2_graph import CorrelationGroup, CampaignDetectionResult
from app.services.event_engine import process_event
from app.services.correlation_engine_v2 import run_correlation, consolidate_group_to_incident
from app.services.spike_detector import detect_spike

logger = logging.getLogger(__name__)

UNITS = [
    {"unit_type": "patrulla_pnp", "name": "Patrulla PNP-01", "call_sign": "PNP-01", "region": "lima", "lat": -12.1500, "lng": -76.9900, "eta_minutes": 8},
    {"unit_type": "patrulla_pnp", "name": "Patrulla PNP-02", "call_sign": "PNP-02", "region": "lima", "lat": -12.1300, "lng": -77.0100, "eta_minutes": 12},
    {"unit_type": "patrulla_pnp", "name": "Patrulla PNP-03", "call_sign": "PNP-03", "region": "lima", "lat": -12.2000, "lng": -76.9400, "eta_minutes": 15},
    {"unit_type": "bomberos", "name": "Unidad de Bomberos VMT-01", "call_sign": "B-VMT", "region": "lima", "lat": -12.2300, "lng": -76.9300, "eta_minutes": 6},
    {"unit_type": "bomberos", "name": "Unidad de Bomberos Lima Centro", "call_sign": "B-LC", "region": "lima", "lat": -12.0500, "lng": -77.0300, "eta_minutes": 10},
    {"unit_type": "ambulancia", "name": "Ambulancia SAMU-01", "call_sign": "SAMU-01", "region": "lima", "lat": -12.1100, "lng": -76.9800, "eta_minutes": 7},
    {"unit_type": "ambulancia", "name": "Ambulancia SAMU-02", "call_sign": "SAMU-02", "region": "lima", "lat": -12.0700, "lng": -77.0500, "eta_minutes": 9},
    {"unit_type": "patrulla_pnp", "name": "Patrulla PNP-04", "call_sign": "PNP-04", "region": "lima", "lat": -12.0900, "lng": -77.0200, "eta_minutes": 11},
    {"unit_type": "bomberos", "name": "Unidad de Bomberos SJM-01", "call_sign": "B-SJM", "region": "lima", "lat": -12.1600, "lng": -76.9700, "eta_minutes": 5},
]

ASSETS = [
    {"asset_type": "hospital", "name": "Hospital Nacional Dos de Mayo", "sub_type": "hospital_general", "lat": -12.0580, "lng": -77.0320, "region": "lima", "capacity": "400_camas"},
    {"asset_type": "hospital", "name": "Hospital María Auxiliadora", "sub_type": "hospital_general", "lat": -12.1600, "lng": -76.9600, "region": "lima", "capacity": "300_camas"},
    {"asset_type": "hospital", "name": "Hospital de Emergencias Villa El Salvador", "sub_type": "emergencia", "lat": -12.2200, "lng": -76.9200, "region": "lima", "capacity": "150_camas"},
    {"asset_type": "comisaria", "name": "Comisaría San Juan de Miraflores", "sub_type": "policial", "lat": -12.1550, "lng": -76.9800, "region": "lima"},
    {"asset_type": "comisaria", "name": "Comisaría Villa María del Triunfo", "sub_type": "policial", "lat": -12.2300, "lng": -76.9300, "region": "lima"},
    {"asset_type": "comisaria", "name": "Comisaría Lima Centro", "sub_type": "policial", "lat": -12.0450, "lng": -77.0350, "region": "lima"},
    {"asset_type": "colegio", "name": "IE Nuestra Señora de la Merced", "sub_type": "educativo", "lat": -12.1450, "lng": -76.9750, "region": "lima"},
    {"asset_type": "colegio", "name": "IE San Juan Bautista", "sub_type": "educativo", "lat": -12.1600, "lng": -76.9900, "region": "lima"},
    {"asset_type": "mercado", "name": "Mercado N° 1 de Surquillo", "sub_type": "comercial", "lat": -12.1100, "lng": -77.0100, "region": "lima"},
    {"asset_type": "mercado", "name": "Mercado Central de Lima", "sub_type": "comercial", "lat": -12.0450, "lng": -77.0280, "region": "lima"},
    {"asset_type": "base_militar", "name": "Base Militar San Juan", "sub_type": "militar", "lat": -12.1700, "lng": -76.9400, "region": "lima"},
    {"asset_type": "aeropuerto", "name": "Aeropuerto Internacional Jorge Chávez", "sub_type": "transporte", "lat": -12.0219, "lng": -77.1144, "region": "callao"},
    {"asset_type": "puente", "name": "Puente Benavides", "sub_type": "via", "lat": -12.1000, "lng": -77.0000, "region": "lima"},
    {"asset_type": "puente", "name": "Puente Atocongo", "sub_type": "via", "lat": -12.1700, "lng": -76.9700, "region": "lima"},
    {"asset_type": "central_electrica", "name": "Subestación Eléctrica SJM", "sub_type": "energia", "lat": -12.1800, "lng": -76.9500, "region": "lima"},
]

def seed_own_units(db: Session) -> list[OwnUnit]:
    existing = db.query(OwnUnit).count()
    if existing > 0:
        logger.info(f"OwnUnits already exist ({existing}), skipping")
        return db.query(OwnUnit).all()

    created = []
    for data in UNITS:
        unit = OwnUnit(
            id=uuid.uuid4(), status="disponible",
            **{k: v for k, v in data.items()}
        )
        db.add(unit)
        created.append(unit)
    db.commit()
    for u in created:
        db.refresh(u)
    logger.info(f"Created {len(created)} own units")
    return created

def seed_critical_assets(db: Session) -> list[CriticalAsset]:
    existing = db.query(CriticalAsset).count()
    if existing > 0:
        logger.info(f"CriticalAssets already exist ({existing}), skipping")
        return db.query(CriticalAsset).all()

    created = []
    for data in ASSETS:
        asset = CriticalAsset(
            id=uuid.uuid4(), **data
        )
        db.add(asset)
        created.append(asset)
    db.commit()
    for a in created:
        db.refresh(a)
    logger.info(f"Created {len(created)} critical assets")
    return created

CLUSTER_EVENTS = {
    "bloqueo_panamericana": [
        {"title": "Bloqueo en Panamericana Sur a la altura de San Juan de Miraflores", "event_type": "bloqueo_vial",
         "content": "Manifestantes bloquean la Panamericana Sur a la altura del puente Atocongo con neumáticos y piedras. El tránsito está completamente detenido en ambos sentidos.",
         "location": "san juan de miraflores", "region": "lima", "district": "san juan de miraflores",
         "source": "RPP_Noticias", "lat": -12.1700, "lng": -76.9700, "hours_ago": 2},
        {"title": "Protesta en SJM bloquea Panamericana Sur - tránsito colapsado", "event_type": "bloqueo_vial",
         "content": "La protesta de pobladores de San Juan de Miraflores ha ocasionado el bloqueo total de la Panamericana Sur. Reportan largas colas de vehículos desde el puente Atocongo hasta Villa María.",
         "location": "san juan de miraflores", "region": "lima", "district": "san juan de miraflores",
         "source": "La_Republica", "lat": -12.1700, "lng": -76.9700, "hours_ago": 2.5},
        {"title": "Manifestantes cortan Panamericana Sur a la altura de Villa El Salvador", "event_type": "bloqueo_vial",
         "content": "Un grupo de manifestantes ha cortado la Panamericana Sur a la altura del distrito de Villa El Salvador. La policía se encuentra en el lugar negociando el desbloqueo.",
         "location": "villa el salvador", "region": "lima", "district": "villa el salvador",
         "source": "El_Comercio", "lat": -12.2100, "lng": -76.9200, "hours_ago": 3},
        {"title": "SUTRAN reporta bloqueo activo en Panamericana Sur km 25", "event_type": "bloqueo_vial",
         "content": "La SUTRAN ha reportado el bloqueo total de la Panamericana Sur en el km 25, a la altura de San Juan de Miraflores. Se recomienda usar rutas alternas por la Av. El Sol.",
         "location": "san juan de miraflores", "region": "lima", "district": "san juan de miraflores",
         "source": "SUTRAN", "lat": -12.1700, "lng": -76.9700, "hours_ago": 1.5},
        {"title": "PNP despeja Panamericana Sur - enfrentamiento con manifestantes", "event_type": "bloqueo_vial",
         "content": "Efectivos de la Policía Nacional del Perú han iniciado el despeje de la Panamericana Sur. Se reportan enfrentamientos con manifestantes que se niegan a desbloquear la vía.",
         "location": "san juan de miraflores", "region": "lima", "district": "san juan de miraflores",
         "source": "RPP_Noticias", "lat": -12.1700, "lng": -76.9700, "hours_ago": 1},
        {"title": "Choque entre manifestantes y policía en bloqueo de Panamericana Sur", "event_type": "bloqueo_vial",
         "content": "Se registran enfrentamientos entre manifestantes y la policía en el bloqueo de la Panamericana Sur. Hay 3 heridos reportados y 5 detenidos según fuentes policiales.",
         "location": "san juan de miraflores", "region": "lima", "district": "san juan de miraflores",
         "source": "Peru21", "lat": -12.1700, "lng": -76.9700, "hours_ago": 0.5},
    ],
    "protesta_centro_lima": [
        {"title": "Marcha de gremios hacia el Centro de Lima", "event_type": "protesta",
         "content": "Diversos gremios y sindicatos marchan hacia el Centro de Lima exigiendo mejores condiciones laborales y el aumento del salario mínimo.",
         "location": "centro de lima", "region": "lima", "district": "lima",
         "source": "La_Republica", "lat": -12.0464, "lng": -77.0300, "hours_ago": 4},
        {"title": "Concentración masiva en la Plaza San Martín", "event_type": "protesta",
         "content": "Miles de personas se concentran en la Plaza San Martín del Centro de Lima. La manifestación transcurre de manera pacífica con consignas sociales y políticas.",
         "location": "centro de lima", "region": "lima", "district": "lima",
         "source": "El_Comercio", "lat": -12.0464, "lng": -77.0300, "hours_ago": 3.5},
        {"title": "Manifestantes cierran la Av. Nicolás de Piérola frente al Congreso", "event_type": "protesta",
         "content": "Los manifestantes han cerrado la Av. Nicolás de Piérola frente al Congreso de la República. La policía ha establecido un cordón de seguridad en el perímetro.",
         "location": "centro de lima", "region": "lima", "district": "lima",
         "source": "RPP_Noticias", "lat": -12.0480, "lng": -77.0320, "hours_ago": 3},
        {"title": "Protesta pacífica en el Centro de Lima - gremios se suman", "event_type": "protesta",
         "content": "La protesta en el Centro de Lima sigue en desarrollo. Gremios de transportistas y comerciantes se han sumado a la manifestación. La Av. Abancay está bloqueada.",
         "location": "centro de lima", "region": "lima", "district": "lima",
         "source": "Andina", "lat": -12.0500, "lng": -77.0280, "hours_ago": 2.5},
        {"title": "Mesa de diálogo entre manifestantes y autoridades en Plaza San Martín", "event_type": "protesta",
         "content": "Se ha instalado una mesa de diálogo entre representantes de los manifestantes y autoridades municipales en la Plaza San Martín. La protesta sigue en curso.",
         "location": "centro de lima", "region": "lima", "district": "lima",
         "source": "Gestion", "lat": -12.0464, "lng": -77.0300, "hours_ago": 1.5},
    ],
    "robo_sjl": [
        {"title": "Robo a mano armada en bodega de San Juan de Lurigancho", "event_type": "criminalidad",
         "content": "Dos sujetos armados asaltaron una bodega en el sector de Canto Rey, San Juan de Lurigancho. Se llevaron la recaudación del día y huyeron en una moto lineal.",
         "location": "san juan de lurigancho", "region": "lima", "district": "san juan de lurigancho",
         "source": "Exitosa", "lat": -12.0000, "lng": -76.9800, "hours_ago": 5},
        {"title": "Asalto a transporte público en San Juan de Lurigancho", "event_type": "criminalidad",
         "content": "Delincuentes asaltaron un bus de transporte público en la Av. Próceres de la Independencia, SJL. Se llevaron pertenencias de 15 pasajeros. No hay heridos.",
         "location": "san juan de lurigancho", "region": "lima", "district": "san juan de lurigancho",
         "source": "RPP_Noticias", "lat": -11.9900, "lng": -76.9700, "hours_ago": 4},
        {"title": "Ola de robos en San Juan de Lurigancho - vecinos denuncian", "event_type": "criminalidad",
         "content": "Vecinos de San Juan de Lurigancho denuncian una ola de robos en el distrito. En las últimas horas se han reportado al menos 5 asaltos en diferentes sectores.",
         "location": "san juan de lurigancho", "region": "lima", "district": "san juan de lurigancho",
         "source": "La_Republica", "lat": -12.0000, "lng": -76.9800, "hours_ago": 3},
        {"title": "PNP captura a presuntos delincuentes en SJL tras persecución", "event_type": "criminalidad",
         "content": "Efectivos de la PNP capturaron a 3 presuntos delincuentes en San Juan de Lurigancho tras una persecución que culminó en el sector de Canto Rey. Se recuperaron objetos robados.",
         "location": "san juan de lurigancho", "region": "lima", "district": "san juan de lurigancho",
         "source": "El_Comercio", "lat": -12.0000, "lng": -76.9800, "hours_ago": 1.5},
    ],
    "solo_events": [
        {"title": "Accidente de tránsito en la Av. Javier Prado deja 2 heridos", "event_type": "accidente_transito",
         "content": "Un choque entre dos vehículos en la Av. Javier Prado dejó 2 personas heridas. El accidente ocurrió a la altura del cruce con la Av. Arequipa.",
         "location": "lima", "region": "lima", "district": "lima",
         "source": "Peru21", "lat": -12.1000, "lng": -77.0400, "hours_ago": 6},
        {"title": "Incendio en almacén de Villa El Salvador - bomberos en acción", "event_type": "incendio",
         "content": "Un incendio de grandes proporciones se registra en un almacén de Villa El Salvador. 4 unidades de bomberos se encuentran en el lugar controlando las llamas.",
         "location": "villa el salvador", "region": "lima", "district": "villa el salvador",
         "source": "Exitosa", "lat": -12.2200, "lng": -76.9300, "hours_ago": 8},
        {"title": "Huaico en Chosica - viviendas afectadas por deslizamiento", "event_type": "huaico",
         "content": "Un huaico en Chosica ha afectado varias viviendas en la zona alta del distrito. Defensa Civil se encuentra evaluando los daños.",
         "location": "chosica", "region": "lima", "district": "chosica",
         "source": "RPP_Noticias", "lat": -11.9400, "lng": -76.7500, "hours_ago": 12},
        {"title": "Corte de luz afecta a 20 mil usuarios en Comas", "event_type": "infraestructura",
         "content": "Un corte de luz afecta a más de 20 mil usuarios en el distrito de Comas. La empresa Edelnor reporta una falla en una subestación eléctrica.",
         "location": "comas", "region": "lima", "district": "comas",
         "source": "Andina", "lat": -11.9400, "lng": -77.0500, "hours_ago": 10},
        {"title": "Reportan actividad sísmica de magnitud 4.2 en Lima", "event_type": "sismo",
         "content": "El Instituto Geofísico del Perú reportó un sismo de magnitud 4.2 con epicentro a 30 km al oeste de Lima. No se reportan daños personales ni materiales.",
         "location": "lima", "region": "lima", "district": "lima",
         "source": "Andina", "lat": -12.0500, "lng": -77.1000, "hours_ago": 14},
    ],
}

def seed_events_for_correlation(db: Session, own_units: list[OwnUnit]) -> dict:
    now = utcnow()
    all_events = []
    stats = {}

    events_before = db.query(Event).count()

    for cluster_name, event_list in CLUSTER_EVENTS.items():
        created = []
        for ed in event_list:
            created_at = now - timedelta(hours=ed["hours_ago"])
            event = process_event(
                db=db,
                title=ed["title"],
                event_type=ed["event_type"],
                summary=ed["content"][:300],
                location=ed["location"],
                region=ed["region"],
                district=ed["district"],
                source=ed["source"],
            )
            if event:
                event.created_at = created_at
                event.last_updated_at = created_at
                if ed.get("lat"):
                    event.lat = ed["lat"]
                if ed.get("lng"):
                    event.lng = ed["lng"]
                created.append(event)
        stats[cluster_name] = len(created)
        all_events.extend(created)

    db.commit()
    for e in all_events:
        db.refresh(e)

    events_after = db.query(Event).count()
    stats["total_new_events"] = events_after - events_before
    stats["total_events"] = events_after
    logger.info(f"Created {stats['total_new_events']} new events for correlation testing")
    return stats

def seed_route_impacts(db: Session, incidents: list[Incident]) -> list[RouteImpact]:
    existing = db.query(RouteImpact).count()
    if existing > 0:
        return db.query(RouteImpact).all()

    created = []
    route_data = [
        (incidents[0], "Panamericana Sur", "carretera", "alto", "Puente Atocongo - Villa María", "Av. El Sol - Av. Los Héroes"),
        (incidents[1], "Carretera Central", "carretera", "critico", "Km 175 - Km 195", "Ruta alterna por La Oroya"),
    ]
    for inc, route_name, route_type, impact, affected_from, alt_route in route_data:
        if inc:
            ri = RouteImpact(
                id=uuid.uuid4(), incident_id=inc.id,
                route_name=route_name, route_type=route_type, impact_level=impact,
                affected_from=affected_from, alternative_route=alt_route,
            )
            db.add(ri)
            created.append(ri)
    db.commit()
    for r in created:
        db.refresh(r)
    logger.info(f"Created {len(created)} route impacts")
    return created

def seed_risk_demo(db: Session) -> dict:
    result = {}

    units = seed_own_units(db)
    result["own_units"] = len(units)

    assets = seed_critical_assets(db)
    result["critical_assets"] = len(assets)

    events_stats = seed_events_for_correlation(db, units)
    result["events"] = events_stats

    incidents = db.query(Incident).all()
    routes = seed_route_impacts(db, incidents)
    result["route_impacts"] = len(routes)

    try:
        db.query(CorrelationGroup).delete()
        db.query(CampaignDetectionResult).delete()
        db.commit()

        groups = run_correlation(db, time_window_minutes=720, distance_km=15, min_similarity=0.30)
        result["correlation_groups_created"] = len(groups)

        if groups:
            for g in groups[:2]:
                try:
                    inc = consolidate_group_to_incident(g.id, db)
                    if inc:
                        result.setdefault("incidents_from_groups", []).append(str(inc.id))
                except Exception as e:
                    logger.warning(f"Could not consolidate group {g.id}: {e}")

        from app.services.correlation.engine import v2_engine
        events_list = db.query(Event).order_by(Event.created_at.desc()).limit(50).all()
        raw_campaigns = v2_engine.detect_campaigns(events_list, time_window_minutes=720)
        campaign_count = 0
        for rc in raw_campaigns:
            event_ids = []
            for e_ref in rc["events"]:
                if isinstance(e_ref, str):
                    event_ids.append(e_ref)
                elif hasattr(e_ref, "id"):
                    event_ids.append(str(e_ref.id))
            if len(event_ids) < 3:
                continue
            campaign = CampaignDetectionResult(
                id=uuid.uuid4(),
                campaign_risk=rc["campaign_risk"],
                coordinated_behavior_score=rc["coordinated_score"],
                event_ids=event_ids,
                incident_ids=[],
                narrative_cluster=f"Cluster: {rc['time_span_minutes']}min, {rc['source_ratio']} fuentes, similitud {rc['avg_text_similarity']}",
                source_count=rc["source_count"],
                time_window_minutes=rc["time_span_minutes"],
                reason=rc.get("reason", f"Detección automática: {rc['size']} eventos, {rc['coordinated_score']} score"),
                recommended_action="Revisar y consolidar eventos relacionados.",
                is_reviewed=False,
            )
            db.add(campaign)
            campaign_count += 1
        db.commit()
        result["campaigns_created"] = campaign_count

        if result.get("incidents_from_groups"):
            from app.services.risk_engine_v2 import evaluate_incident
            inc_id = uuid.UUID(result["incidents_from_groups"][0])
            risk_result = evaluate_incident(inc_id, db)
            result["first_incident_risk"] = risk_result.get("risk_score")
            result["first_incident_level"] = risk_result.get("severity")

        db.commit()
    except Exception as e:
        logger.error(f"Seed risk demo error: {e}", exc_info=True)
        result["seed_error"] = str(e)

    db.commit()
    return result
