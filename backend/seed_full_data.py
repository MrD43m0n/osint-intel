"""
Full seed script: incidents, tasks, alerts, sitrep, risk analytics, entities, graph.
Run: cd backend && ./venv/bin/python seed_full_data.py
"""
import sys, os, uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.utils.time_utils import utcnow
from app.models.event import Event
from app.models.alert import Alert
from app.models.cop import (
    Incident, IncidentUpdate, IncidentSource, IncidentEvidence,
    OperationalTask, DecisionRecommendation, RouteImpact, CopSnapshot,
)
from app.models.c2_graph import (
    Entity, EntityMention, RelationshipEdge,
    CorrelationGroup, CampaignDetectionResult, DecisionLog,
)
from app.models.sitrep import (
    Source, SourceReliability, Watchlist, AlertRule, OperatorAction, SituationReport,
)
from app.models.cop import OwnUnit

now = utcnow()

def uid():
    return uuid.uuid4()

def ts(hours_ago=0):
    return now - timedelta(hours=hours_ago)


def seed(db):
    # ── 1. Get existing data references ──────────────────────────
    units = db.query(OwnUnit).all()
    events = db.query(Event).all()
    unit_ids = [u.id for u in units]
    event_ids = [e.id for e in events]

    if not unit_ids:
        print("[!] Run seed_c2_data.py first (need own units)")
        return
    if not event_ids:
        print("[!] Need at least some events (run /raw-items/ingest-demo)")

    # ── 2. INCIDENTS (8 diverse) ─────────────────────────────────
    incidents = []
    incident_data = [
        {
            "id": uid(), "incident_type": "criminalidad",
            "title": "Robo armado en distrito de San Juan de Miraflores",
            "description": "Grupo armado asaltó una flota de transportistas en la av. Los Héroes. 3 vehículos afectados, 2 heridos leves.",
            "status": "confirmado", "severity": "alto", "confidence": 0.88,
            "source_system": "bomberos", "source_name": "Policía Nacional",
            "location_text": "Av. Los Héroes, San Juan de Miraflores",
            "region": "lima", "province": "lima", "district": "san juan de miraflores",
            "lat": -12.1550, "lng": -76.9850, "risk_score": 0.78,
            "assigned_to": "Subof. García", "created_by": "admin",
            "tags": ["robo", "armado", "transporte"],
            "created_at": ts(48), "updated_at": ts(6),
        },
        {
            "id": uid(), "incident_type": "desastre_natural",
            "title": "Deslizamiento en Carretera Central - Junín",
            "description": "Deslizamiento de tierra bloqueó la Carretera Central en el km 185, sección Huancayo-Tarma. Corte total de vía.",
            "status": "en_evaluacion", "severity": "critico", "confidence": 0.95,
            "source_system": "sutran", "source_name": "SUTRAN",
            "location_text": "Km 185, Carretera Central",
            "region": "junin", "province": "huancayo", "district": "el tambo",
            "lat": -12.0500, "lng": -75.2167, "risk_score": 0.92,
            "affected_route": "Carretera Central", "route_impact": "bloqueo_total",
            "created_by": "admin",
            "tags": ["deslizamiento", "via", "bloqueo"],
            "created_at": ts(12), "updated_at": ts(2),
        },
        {
            "id": uid(), "incident_type": "seguridad_publica",
            "title": "Manifestación masiva en Plaza San Martín",
            "description": "Concentración de ~5000 personas exigiendo mejora de servicios básicos. Posible escalada. Presencia de grupos radicales reportada.",
            "status": "nuevo", "severity": "medio", "confidence": 0.72,
            "source_system": "noticias", "source_name": "RPP Noticias",
            "location_text": "Plaza San Martín, Centro de Lima",
            "region": "lima", "province": "lima", "district": "lima",
            "lat": -12.0464, "lng": -77.0300, "risk_score": 0.55,
            "created_by": "analyst_01",
            "tags": ["manifestacion", "protesta", "orden_publico"],
            "created_at": ts(3), "updated_at": ts(1),
        },
        {
            "id": uid(), "incident_type": "infraestructura",
            "title": "Fuga de gas en Villa María del Triunfo",
            "description": "Fuga de gas natural detectada en la AA.HH. 27 de Octubre. Evacuación preventiva de 200 familias. Bomberos en zona.",
            "status": "confirmado", "severity": "alto", "confidence": 0.91,
            "source_system": "bomberos", "source_name": "Cuerpo de Bomberos de Lima",
            "location_text": "AA.HH. 27 de Octubre, Villa María del Triunfo",
            "region": "lima", "province": "lima", "district": "villa maria del triunfo",
            "lat": -12.2333, "lng": -76.9333, "risk_score": 0.81,
            "assigned_to": "Bomberos VMT", "created_by": "admin",
            "tags": ["gas", "evacuacion", "bomberos"],
            "created_at": ts(8), "updated_at": ts(1),
        },
        {
            "id": uid(), "incident_type": "criminalidad",
            "title": "Extorsión a comerciantes en Surquillo",
            "description": "Red de extorsión activa en el mercado N° 1 de Surquillo. Múltiples denuncias en las últimas 2 semanas. 12 víctimas identificadas.",
            "status": "assigned", "severity": "alto", "confidence": 0.85,
            "source_system": "pnp", "source_name": "División de Investigación Criminal",
            "location_text": "Mercado N° 1, Surquillo",
            "region": "lima", "province": "lima", "district": "surquillo",
            "lat": -12.1100, "lng": -77.0100, "risk_score": 0.73,
            "assigned_to": "Detective Ramos", "created_by": "analyst_02",
            "tags": ["extorsion", "red_criminal", "mercado"],
            "created_at": ts(72), "updated_at": ts(4),
        },
        {
            "id": uid(), "incident_type": "salud",
            "title": "Brote de dengue en Piura",
            "description": "156 casos confirmados de dengue tipo 2 en las provincias de Piura y Sullana. 12 hospitalizados. Riesgo de propagación regional.",
            "status": "confirmado", "severity": "critico", "confidence": 0.93,
            "source_system": "minsa", "source_name": "Centro Nacional de Epidemiología",
            "location_text": "Regional Piura",
            "region": "piura", "province": "piura", "district": "piura",
            "lat": -5.1945, "lng": -80.6328, "risk_score": 0.88,
            "created_by": "admin",
            "tags": ["dengue", "epidemia", "salud_publica"],
            "created_at": ts(120), "updated_at": ts(12),
        },
        {
            "id": uid(), "incident_type": "mineria_ilegal",
            "title": "Operación contra minería ilegal en Madre de Dios",
            "description": "La PNP y el MINEM desarticularon 3 campamentos ilegales en la Reserva Nacional Tambopata. 15 detenidos, 2 retroexcavadoras incautadas.",
            "status": "closed", "severity": "medio", "confidence": 0.97,
            "source_system": "pnp", "source_name": "PNP - DIRSESCRI",
            "location_text": "Reserva Nacional Tambopata",
            "region": "madre_de_dios", "province": "tambopata", "district": "inambari",
            "lat": -13.1000, "lng": -70.5000, "risk_score": 0.45,
            "assigned_to": "Cmdte. Paredes", "created_by": "admin",
            "tags": ["mineria_ilegal", "operacion", "medio_ambiente"],
            "created_at": ts(168), "updated_at": ts(24),
            "closed_at": ts(24),
        },
        {
            "id": uid(), "incident_type": "ciberseguridad",
            "title": "Ataque DDoS a portal gubernamental de Arequipa",
            "description": "Ataque de denegación de servicio contra el portal web de la Municipalidad Provincial de Arequipa. Servicio caído por 4 horas.",
            "status": "nuevo", "severity": "medio", "confidence": 0.68,
            "source_system": "ciberseguridad", "source_name": "CERT.PE",
            "location_text": "Portal web - Arequipa",
            "region": "arequipa", "province": "arequipa", "district": "arequipa",
            "lat": -16.4090, "lng": -71.5375, "risk_score": 0.52,
            "created_by": "analyst_03",
            "tags": ["ddos", "ciber", "gobierno"],
            "created_at": ts(6), "updated_at": ts(1),
        },
    ]

    for d in incident_data:
        inc = Incident(**d)
        db.add(inc)
        incidents.append(inc)
    db.flush()
    print(f"[+] {len(incidents)} incidents created")

    # ── 3. INCIDENT UPDATES (timeline data) ─────────────────────
    update_data = [
        (incidents[0], "deteccion", "Incidente detectado por monitoreo automático", None, "alto", "nuevo", "confirmado", "sistema", ts(48)),
        (incidents[0], "asignacion", "Patrulla PNP-12 asignada al sector", None, "alto", "confirmado", "confirmado", "Subof. García", ts(44)),
        (incidents[0], "escalada", "Se confirma presencia de 4 sujetos armados", "alto", "critico", "confirmado", "confirmado", "Subof. García", ts(12)),
        (incidents[0], "resolucion", "Sujetos dieron fuga. Se asegura zona. 2 heridos trasladados a hospital.", "critico", "alto", "confirmado", "confirmado", "Subof. García", ts(6)),

        (incidents[1], "deteccion", "Reporte SUTRAN: deslizamiento activo", None, "critico", "nuevo", "en_evaluacion", "sistema", ts(12)),
        (incidents[1], "evaluacion", "Equipo de ingeniería evalúa estabilidad del talud", "critico", "critico", "en_evaluacion", "en_evaluacion", "Ing. Mendoza", ts(6)),
        (incidents[1], "actualizacion", "Se descarta apertura parcial. Vía permanece bloqueada.", "critico", "critico", "en_evaluacion", "en_evaluacion", "Ing. Mendoza", ts(2)),

        (incidents[3], "deteccion", "Llamada al 116 reporta fuga de gas", None, "alto", "nuevo", "confirmado", "Bomberos Lima", ts(8)),
        (incidents[3], "despliegue", "3 unidades de bomberos desplegadas en zona", None, "critico", "confirmado", "confirmado", "Bomberos VMT", ts(6)),
        (incidents[3], "control", "Fuga controlada. Evacuación parcial en curso.", "critico", "alto", "confirmado", "confirmado", "Bomberos VMT", ts(3)),
    ]

    for inc, action, desc, prev_s, new_s, prev_st, new_st, operator, at in update_data:
        db.add(IncidentUpdate(
            id=uid(), incident_id=inc.id, action=action, description=desc,
            previous_severity=prev_s, new_severity=new_s,
            previous_status=prev_st, new_status=new_st,
            operator=operator, created_at=at,
        ))
    print(f"[+] {len(update_data)} incident updates created")

    # ── 4. INCIDENT SOURCES ──────────────────────────────────────
    source_data = [
        (incidents[0], "social_media", "Twitter/X", "https://twitter.com/policia/status/123", "Alerta robo armado San Juan de Miraflores", 0.8, True),
        (incidents[0], "news", "RPP Noticias", "https://rpp.pe/noticia/123", "Armed robbery targets transport fleet", 0.9, True),
        (incidents[1], "government", "SUTRAN", "https://sutran.gob.pe/alerta/456", "Corte Carretera Central km 185", 0.95, True),
        (incidents[1], "social_media", "Twitter/X", "https://twitter.com/usuario/789", "Photo of landslide blocking road", 0.6, False),
        (incidents[3], "emergency", "Cuerpo de Bomberos", "https://cblima.gob.pe/parte/101", "Fuga de gas VMT", 0.92, True),
        (incidents[5], "government", "MINSA", "https://ins.gob.pe/epidemiologia/202", "Boletín epidemiológico Piura", 0.97, True),
    ]

    for inc, stype, sname, url, title, conf, primary in source_data:
        db.add(IncidentSource(
            id=uid(), incident_id=inc.id, source_type=stype, source_name=sname,
            url=url, title=title, confidence=conf, is_primary=primary,
            published_at=inc.created_at, created_at=inc.created_at,
        ))
    print(f"[+] {len(source_data)} incident sources created")

    # ── 5. INCIDENT EVIDENCE ─────────────────────────────────────
    evidence_data = [
        (incidents[0], "foto", "https://storage.osint.ejemplo/fotos/robo_001.jpg", "Fotografía del lugar de los hechos", "Subof. García"),
        (incidents[0], "video", "https://storage.osint.ejemplo/videos/camara_001.mp4", "Cámara de seguridad del sector", "Detective Ramos"),
        (incidents[1], "foto", "https://storage.osint.ejemplo/fotos/deslizamiento_001.jpg", "Imagen aérea del deslizamiento", "Ing. Mendoza"),
        (incidents[3], "documento", "https://storage.osint.ejemplo/docs/parte_bomberos_101.pdf", "Parte oficial de bomberos", "Bomberos VMT"),
    ]

    for inc, etype, url, desc, uploader in evidence_data:
        db.add(IncidentEvidence(
            id=uid(), incident_id=inc.id, evidence_type=etype, url=url,
            description=desc, uploaded_by=uploader, created_at=inc.created_at,
        ))
    print(f"[+] {len(evidence_data)} evidence items created")

    # ── 6. OPERATIONAL TASKS ─────────────────────────────────────
    task_data = [
        (str(incidents[0].id), unit_ids[0], "Requisa del sector", "Realizar requisa en zona de 2 cuadras alrededor del punto de incidente", "alta", "completada", "Subof. García", "admin", ts(44), ts(40)),
        (str(incidents[0].id), unit_ids[1], "Persecución de sospechosos", "Seguimiento de vehículo sospechoso hacia el cono sur", "critica", "completada", "Patrullero Vargas", "admin", ts(42), ts(38)),
        (str(incidents[1].id), unit_ids[2], "Reconocimiento aéreo del deslizamiento", "Drone de reconocimiento evalúa extensión del deslizamiento", "alta", "pendiente", "Operador Drone-1", "admin", ts(10), None),
        (str(incidents[1].id), None, "Coordinar desvío vial", "Establecer ruta alternativa por La Oroya", "critica", "pendiente", "Coord. Tránsito", "analyst_01", ts(8), None),
        (str(incidents[3].id), unit_ids[3], "Evacuación preventiva", "Evacuar 200 familias del perímetro de seguridad", "critica", "completada", "Brigada VMT", "admin", ts(6), ts(3)),
        (str(incidents[3].id), unit_ids[0], "Seguridad perimetral", "Mantener perímetro de seguridad - evitar ingreso de civiles", "alta", "pendiente", "Subof. García", "admin", ts(5), None),
        (str(incidents[4].id), unit_ids[1], "Visita a víctimas de extorsión", "Interview 5 affected merchants for testimony", "media", "completada", "Detective Ramos", "analyst_02", ts(48), ts(40)),
        (str(incidents[5].id), None, "Coordinar respuesta epidemiológica", "Activar comité de emergencia regional", "critica", "completada", "Epidemiólogo Jefe", "admin", ts(100), ts(96)),
        (str(incidents[7].id), unit_ids[4], "Investigar origen del ataque", "Analizar logs del servidor para identificar fuente del DDoS", "media", "pendiente", "Analista TI", "analyst_03", ts(4), None),
    ]

    for inc_sid, uid_val, title, desc, pri, status, assigned, creator, created, completed in task_data:
        db.add(OperationalTask(
            id=uid(), incident_id=inc_sid, unit_id=uid_val,
            title=title, description=desc, priority=pri, status=status,
            assigned_to=assigned, created_by=creator,
            due_at=completed or (created + timedelta(hours=24)),
            completed_at=completed, created_at=created,
        ))
    print(f"[+] {len(task_data)} operational tasks created")

    # ── 7. DECISION RECOMMENDATIONS ──────────────────────────────
    rec_data = [
        (incidents[0], "risk_escalation", "Activar protocolo anti-extorsión", "Se recomienda activar el protocolo de extorsión dado el patrón de ataques similares en la zona.", "alta", True, "admin", ts(24)),
        (incidents[1], "risk_escalation", "Cerrar Carretera Central 48h más", "Evaluación geológica sugiere riesgo de segundo deslizamiento. Mantener cierre preventivo.", "critica", False, None, ts(4)),
        (incidents[2], "threat_detected", "Desplegar intelligence gathering", "Identificar líderes de manifestación y posibles grupos infiltrados.", "media", False, None, ts(2)),
        (incidents[4], "pattern_match", "Ampliar investigación a otros mercados", "Patrón de extorsión similar reportado en Surco y San Borja. Considerar unificación de expediente.", "alta", False, None, ts(24)),
        (incidents[5], "risk_escalation", "Declarar emergencia epidemiológica regional", "156 casos superan umbral. Se requiere intervención MASIVA del MINSA.", "critica", True, "admin", ts(48)),
    ]

    for inc, ttype, title, desc, pri, applied, app_by, at in rec_data:
        db.add(DecisionRecommendation(
            id=uid(), incident_id=inc.id, trigger_type=ttype,
            title=title, description=desc, priority=pri,
            is_applied=applied, applied_by=app_by,
            applied_at=at if applied else None, created_at=at,
        ))
    print(f"[+] {len(rec_data)} decision recommendations created")

    # ── 8. DECISION LOGS ─────────────────────────────────────────
    log_data = [
        (incidents[0], "escalation", "Escala a criticidad alta", "Se escala nivel de severidad dado patrón de violencia creciente", "admin", 0.55, 0.78, "Sujetos captados en cámaras", "presencia_confirmada", 480, "exitoso", "escalado"),
        (incidents[1], "risk_assessment", "Evaluación de riesgo geológico", "Equipo de geología confirma riesgo alto de segundo deslizamiento", "Ing. Mendoza", 0.70, 0.92, None, "riesgo_confirmado", 120, "exitoso", "evaluado"),
        (incidents[4], "investigation", "Apertura de carpeta de investigación", "Se inicia carpeta penal por extorsión agravada", "Detective Ramos", 0.50, 0.73, None, "investigacion_abierta", 240, "exitoso", "investigado"),
        (incidents[5], "risk_assessment", "Activación de comité de emergencia", "Se activa COES regional por brote de dengue", "Epidemiólogo Jefe", 0.60, 0.88, None, "comite_activo", 60, "exitoso", "activado"),
    ]

    for inc, dtype, title, desc, operator, rb, ra, prev, new, dur, result, outcome in log_data:
        db.add(DecisionLog(
            id=uid(), incident_id=inc.id, decision_type=dtype,
            title=title, description=desc, operator=operator,
            previous_state=prev, new_state=new,
            risk_score_before=rb, risk_score_after=ra,
            duration_minutes=dur, result=result, outcome=outcome,
            created_at=inc.updated_at,
        ))
    print(f"[+] {len(log_data)} decision logs created")

    # ── 9. ALERTS ────────────────────────────────────────────────
    alert_data = [
        (event_ids[0] if event_ids else None, "alto", "Riesgo de escalada en zona de protesta detectado", 0.72, "active"),
        (event_ids[0] if event_ids else None, "critico", "Incendio estructural reportado en distrito de Comas", 0.89, "active"),
        (event_ids[1] if event_ids else None, "medio", "Inundación menor en quebrada del Rímac", 0.45, "reviewed"),
        (None, "alto", "Brote de dengue en Piura supera umbral epidemiológico", 0.85, "active"),
        (None, "critico", "Deslizamiento bloquea Carretera Central - emergencia vial", 0.92, "active"),
        (None, "medio", "Ataque DDoS contra portal gubernamental de Arequipa", 0.52, "active"),
        (None, "alto", "Red de extorsión activa en mercados de Surquillo", 0.73, "active"),
        (event_ids[1] if event_ids else None, "medio", "Manifestación masiva en centro de Lima - riesgo de disturbios", 0.55, "reviewed"),
        (None, "critico", "Fuga de gas en Villa María del Triunfo - evacuación en curso", 0.81, "active"),
        (None, "medio", "Operación contra minería ilegal en Madre de Dios completada", 0.35, "reviewed"),
    ]

    for eid, sev, msg, rs, status in alert_data:
        db.add(Alert(
            event_id=eid, severity=sev, message=msg,
            risk_score=rs, status=status,
            created_at=ts(72 - alert_data.index((eid, sev, msg, rs, status)) * 6),
        ))
    print(f"[+] {len(alert_data)} alerts created")

    # ── 10. ENTITIES (graph) ─────────────────────────────────────
    entity_data = [
        ("persona", "Comandante Paredes", "comandante paredes", "militar", "Oficial PNP a cargo de operativo anti-minería"),
        ("organizacion", "Policía Nacional del Perú", "policia nacional del peru", "seguridad", "Cuerpo policial principal del país"),
        ("lugar", "San Juan de Miraflores", "san juan de miraflores", "distrito", "Distrito del cono sur de Lima"),
        ("organizacion", "Cuerpo de Bomberos de Lima", "cuerpo de bomberos de lima", "emergencia", "Servicio de emergencias contra incendios"),
        ("lugar", "Carretera Central", "carretera central", "via", "Principal vía que conecta Lima con el centro del país"),
        ("persona", "Detective Ramos", "detective ramos", "investigador", "Detective de la DIVINCRI"),
        ("lugar", "Reserva Nacional Tambopata", "reserva nacional tambopata", "area_protegida", "Área natural protegida en Madre de Dios"),
        ("organizacion", "MINSA", "minsa", "salud", "Ministerio de Salud del Perú"),
        ("lugar", "Plaza San Martín", "plaza san martin", "plaza", "Plaza principal del centro histórico de Lima"),
        ("organizacion", "CERT.PE", "cert.pe", "ciberseguridad", "Equipo de Respuesta ante Incidentes de Seguridad Informática"),
    ]

    entities = []
    for etype, name, norm, cat, desc in entity_data:
        e = Entity(id=uid(), entity_type=etype, name=name, normalized_name=norm,
                   category=cat, description=desc, mention_count=3, created_at=ts(168))
        db.add(e)
        entities.append(e)
    db.flush()
    print(f"[+] {len(entities)} entities created")

    # ── 11. ENTITY MENTIONS ──────────────────────────────────────
    mention_data = [
        (entities[1], incidents[0], None, "Policía Nacional desplegada en zona", 0.9, "responsable"),
        (entities[2], incidents[0], None, "Robo armado en San Juan de Miraflores", 0.85, "ubicacion"),
        (entities[3], incidents[3], None, "Bomberos controlaron fuga de gas en VMT", 0.95, "responsable"),
        (entities[4], incidents[1], None, "Deslizamiento bloqueó la Carretera Central", 0.92, "ubicacion"),
        (entities[5], incidents[4], None, "Detective Ramos lidera investigación de extorsión", 0.88, "responsable"),
        (entities[6], incidents[6], None, "Operación en Reserva Nacional Tambopata", 0.97, "ubicacion"),
        (entities[7], incidents[5], None, "MINSA coordina respuesta epidemiológica en Piura", 0.93, "responsable"),
        (entities[8], incidents[2], None, "Manifestación en Plaza San Martín", 0.75, "ubicacion"),
        (entities[9], incidents[7], None, "CERT.PE investiga ataque DDoS", 0.70, "responsable"),
    ]

    for entity, inc, event, text, conf, role in mention_data:
        db.add(EntityMention(
            id=uid(), entity_id=entity.id, incident_id=inc.id,
            event_id=event, mention_text=text, confidence=conf, role=role,
            created_at=inc.created_at,
        ))
    print(f"[+] {len(mention_data)} entity mentions created")

    # ── 12. RELATIONSHIP EDGES ───────────────────────────────────
    edge_data = [
        (entities[1], entities[2], "patrolled_by", 0.8, "PNP patrulla San Juan de Miraflores"),
        (entities[3], entities[0], "commanded_by", 0.9, "Bomberos responden con oficial a cargo"),
        (entities[4], entities[1], "monitored_by", 0.7, "PNP monitorea Carretera Central"),
        (entities[5], entities[1], "belongs_to", 0.95, "Detective Ramos es parte de PNP"),
        (entities[6], entities[7], "protected_by", 0.6, "MINSA involvement in Tambopata area"),
        (entities[8], entities[1], "secured_by", 0.8, "PNP asegura Plaza San Martín"),
        (entities[9], entities[7], "collaborates_with", 0.5, "CERT.PE y MINSA comparten datos"),
    ]

    for src, tgt, rtype, strength, ctx in edge_data:
        db.add(RelationshipEdge(
            id=uid(), source_entity_id=src.id, target_entity_id=tgt.id,
            relationship_type=rtype, strength=strength, context=ctx,
            created_at=ts(48), last_seen_at=ts(1),
        ))
    print(f"[+] {len(edge_data)} relationship edges created")

    # ── 13. CORRELATION GROUPS ───────────────────────────────────
    inc_ids_all = [str(i.id) for i in incidents]

    corr_data = [
        {
            "correlation_score": 0.82,
            "event_ids": event_ids[:2] if len(event_ids) >= 2 else event_ids,
            "incident_ids": [str(incidents[0].id), str(incidents[4].id)],
            "main_incident_id": incidents[4].id,
            "primary_type": "criminalidad",
            "primary_location": "Cono Sur Lima",
            "narrative_keywords": ["extorsion", "robo", "transporte", "violencia"],
            "source_count": 5, "time_span_minutes": 4320.0,
        },
        {
            "correlation_score": 0.75,
            "event_ids": event_ids[1:] if len(event_ids) >= 2 else event_ids,
            "incident_ids": [str(incidents[1].id), str(incidents[3].id)],
            "main_incident_id": incidents[1].id,
            "primary_type": "infraestructura",
            "primary_location": "Lima - Junín",
            "narrative_keywords": ["deslizamiento", "fuga_gas", "evacuacion", "emergencia"],
            "source_count": 3, "time_span_minutes": 720.0,
        },
    ]

    for cd in corr_data:
        db.add(CorrelationGroup(id=uid(), **cd, created_at=ts(24), updated_at=ts(2)))
    print(f"[+] {len(corr_data)} correlation groups created")

    # ── 14. CAMPAIGN DETECTIONS ──────────────────────────────────
    camp_data = [
        {
            "campaign_risk": "high",
            "coordinated_behavior_score": 0.78,
            "event_ids": event_ids[:3] if len(event_ids) >= 3 else event_ids,
            "incident_ids": [str(incidents[0].id), str(incidents[4].id)],
            "narrative_cluster": "Patrón de violencia contra transportistas en Lima Sur. Posible grupo organizado coordinando ataques.",
            "source_count": 8, "time_window_minutes": 4320.0,
            "reason": "Múltiples incidentes de robo y extorsión con patrón temporal y geográfico similar",
            "recommended_action": "Activar unidad especializada. Coordinar con fiscalía para unificar expedientes.",
            "is_reviewed": True, "reviewed_by": "admin",
        },
        {
            "campaign_risk": "medium",
            "coordinated_behavior_score": 0.55,
            "event_ids": event_ids[1:] if len(event_ids) >= 2 else event_ids,
            "incident_ids": [str(incidents[1].id)],
            "narrative_cluster": "Eventos climáticos extremos afectan infraestructura vial en centro del país. Posible correlación con temporada de lluvias.",
            "source_count": 4, "time_window_minutes": 1440.0,
            "reason": "Deslizamientos recurrentes en zona geológicamente inestable",
            "recommended_action": "Monitoreo geológico continuo. Evaluar cierres preventivos en temporada de lluvias.",
            "is_reviewed": False,
        },
    ]

    for cd in camp_data:
        db.add(CampaignDetectionResult(id=uid(), **cd, created_at=ts(12)))
    print(f"[+] {len(camp_data)} campaign detections created")

    # ── 15. SOURCES (intel) ──────────────────────────────────────
    src_data = [
        ("Policía Nacional del Perú", "gobierno", "https://www.gob.pe/pnp", 0.85),
        ("Cuerpo de Bomberos de Lima", "emergencia", "https://cblima.gob.pe", 0.90),
        ("SUTRAN", "gobierno", "https://sutran.gob.pe", 0.92),
        ("MINSA - INS", "gobierno", "https://www.gob.pe/minsa", 0.88),
        ("RPP Noticias", "medio_digital", "https://rpp.pe", 0.75),
        ("Twitter/X - Monitoreo", "redes_sociales", "https://twitter.com", 0.50),
        ("CERT.PE", "gobierno", "https://cert.pe", 0.87),
        ("Comunidad de Inteligencia", "humana", None, 0.65),
    ]

    sources = []
    for name, stype, url, rel in src_data:
        s = Source(id=uid(), name=name, type=stype, url=url,
                   reliability_score=rel, is_active=True, last_fetch_at=ts(2))
        db.add(s)
        sources.append(s)
    db.flush()
    print(f"[+] {len(sources)} intel sources created")

    # ── 16. SOURCE RELIABILITY ───────────────────────────────────
    for i, ev_id in enumerate(event_ids[:5] if len(event_ids) >= 5 else event_ids):
        db.add(SourceReliability(
            id=uid(), source_name=sources[i % len(sources)].name,
            event_id=ev_id, reliability_score=0.5 + (i * 0.1),
            verification_status=["pendiente", "verificado", "verificado", "cuestionado", "pendiente"][i % 5],
            notes=f"Auto-evaluación para evento {ev_id}",
        ))
    print(f"[+] {min(5, len(event_ids))} source reliability records created")

    # ── 17. WATCHLISTS ───────────────────────────────────────────
    watch_data = [
        ("Extorsionadores Cono Sur", "Red de extorsión activa en mercados del cono sur", "organizacion", "red_extorsion_cono_sur", 0.6, "admin"),
        ("Grupos radicales Lima", "Posibles infiltrados en manifestaciones", "persona", "grupos_radicales_lima", 0.7, "analyst_01"),
        ("Minería ilegal Madre de Dios", "Operadores de minería ilegal en Tambopata", "organizacion", "mineria_tambopata", 0.5, "admin"),
        ("Dengue Piura", "Monitoreo epidemiológico Piura", "keyword", "dengue_piura", 0.4, "analyst_02"),
        ("Ciberataques", "Fuentes de ataques DDoS contra infraestructura nacional", "ip_address", "ciberataques_peru", 0.8, "analyst_03"),
    ]

    for name, desc, etype, evalue, thresh, creator in watch_data:
        db.add(Watchlist(
            id=uid(), name=name, description=desc, entity_type=etype,
            entity_value=evalue, risk_threshold=thresh, is_active=True,
            created_by=creator,
        ))
    print(f"[+] {len(watch_data)} watchlists created")

    # ── 18. ALERT RULES ──────────────────────────────────────────
    rule_data = [
        ("Riesgo Crítico", "Alertar cuando risk_score > 0.85", "threshold",
         {"field": "risk_score", "operator": ">", "value": 0.85}, "critico", ["email", "websocket"], 15),
        ("Brote Epidemiológico", "Alertar si >100 casos confirmados", "threshold",
         {"field": "cases_count", "operator": ">", "value": 100}, "critico", ["email"], 60),
        ("Nuevos Incidentes", "Alertar por cada incidente nuevo de severidad alta+", "event",
         {"field": "severity", "operator": "in", "value": ["alto", "critico"]}, "alto", ["websocket"], 5),
        ("Deslizamiento Vial", "Alertar por deslizamientos que bloqueen vías", "keyword",
         {"keywords": ["deslizamiento", "bloqueo", "vía", "carretera"]}, "alto", ["email", "websocket"], 30),
    ]

    for name, desc, rtype, cond, sev, channels, cooldown in rule_data:
        db.add(AlertRule(
            id=uid(), name=name, description=desc, rule_type=rtype,
            condition=cond, severity=sev, is_active=True,
            notify_channels=channels, cooldown_minutes=cooldown,
            created_by="admin",
        ))
    print(f"[+] {len(rule_data)} alert rules created")

    # ── 19. OPERATOR ACTIONS ─────────────────────────────────────
    action_data = [
        (incidents[0], None, "admin", "assign_unit", "Asignar patrulla al sector", None, {"status": "asignado"}, 45, "exitoso"),
        (incidents[0], None, "admin", "escalate", "Escalar severidad a alto", {"severity": "medio"}, {"severity": "alto"}, 5, "exitoso"),
        (incidents[1], None, "Ing. Mendoza", "close_road", "Cerrar Carretera Central km 185", {"status": "abierta"}, {"status": "cerrada"}, 120, "exitoso"),
        (incidents[3], None, "admin", "evacuate", "Evacuación preventiva 200 familias", {"familias": 0}, {"familias": 200}, 180, "exitoso"),
        (incidents[4], None, "analyst_02", "create_case", "Crear expediente de investigación", None, {"expediente": "EXP-2026-001"}, 30, "exitoso"),
        (incidents[5], None, "admin", "activate_coep", "Activar COE epidemiológico Piura", None, {"coep": "activo"}, 60, "exitoso"),
    ]

    for inc, eid, operator, action, desc, prev, new, dur, result in action_data:
        db.add(OperatorAction(
            id=uid(), incident_id=inc.id, event_id=eid,
            operator=operator, action=action, description=desc,
            previous_state=prev, new_state=new,
            duration_minutes=dur, result=result,
            created_at=inc.updated_at,
        ))
    print(f"[+] {len(action_data)} operator actions created")

    # ── 20. SITUATION REPORTS ────────────────────────────────────
    sitrep_data = [
        ("SITREP-2026-001", "Informe Diario de Seguridad - Lima Sur", "diario", "admin",
         incidents[0].id, [e for e in event_ids[:3]],
         {"resumen": "3 incidentes en Lima Sur", "severidad_media": 0.68},
         "Resumen: 2 incidentes de criminalidad + 1 manifestación. Riesgo medio-alto.",
         "medio", 0.68, 0.78, 3, True, ts(2)),
        ("SITREP-2026-002", "Situación Vial - Carretera Central", "especial", "Ing. Mendoza",
         incidents[1].id, [],
         {"bloqueos": 1, "desvíos": 2},
         "Carretera Central km 185 bloqueada por deslizamiento. Ruta alternativa por La Oroya activada.",
         "critico", 0.92, 0.92, 0, True, ts(6)),
        ("SITREP-2026-003", "Resumen Epidemiológico - Piura", "especial", "admin",
         incidents[5].id, [],
         {"casos_confirmados": 156, "hospitalizados": 12},
         "Brote de dengue tipo 2 en Piura. 156 casos confirmados. Riesgo de propagación regional.",
         "critico", 0.88, 0.88, 0, False, ts(12)),
        ("SITREP-2026-004", "Resumen Semanal de Inteligencia", "semanal", "analyst_01",
         None, event_ids[:5] if len(event_ids) >= 5 else event_ids,
         {"total_incidentes": 8, "criticos": 2, "altos": 3},
         "Semana: 8 incidentes, 2 críticos (deslizamiento + dengue), 3 altos (criminalidad). Tendencia creciente en criminalidad.",
         "alto", 0.73, 0.92, 8, False, ts(24)),
    ]

    for sid, title, rtype, gen_by, inc_id, eids, data, summary, rl, avg_rs, max_rs, total, pub, pub_at in sitrep_data:
        db.add(SituationReport(
            id=sid, title=title, report_type=rtype, generated_by=gen_by,
            incident_id=inc_id, event_ids=eids, data_json=data,
            summary=summary, risk_level=rl, avg_risk_score=avg_rs,
            max_risk_score=max_rs, total_events=total,
            is_published=pub, published_at=pub_at if pub else None,
        ))
    print(f"[+] {len(sitrep_data)} situation reports created")

    # ── 21. ROUTE IMPACTS ────────────────────────────────────────
    # Link existing route impacts to incidents
    existing_ri = db.query(RouteImpact).first()
    if existing_ri:
        existing_ri.incident_id = incidents[1].id
        existing_ri.description = "Deslizamiento en km 185 bloquea vía completamente"
        print("[+] Linked existing route impact to deslizamiento incident")

    # ── 22. SNAPSHOTS ────────────────────────────────────────────
    db.add(CopSnapshot(
        id=uid(), snapshot_type="daily_summary",
        data={
            "incidents_by_status": {"nuevo": 2, "confirmado": 3, "en_evaluacion": 1, "assigned": 1, "closed": 1},
            "incidents_by_severity": {"critico": 2, "alto": 3, "medio": 3},
            "top_regions": ["lima", "piura", "junin"],
            "risk_trend": "ascending",
        },
        incident_count=8, critical_count=2, resource_count=len(units),
        created_at=ts(1),
    ))
    print("[+] 1 COP snapshot created")

    db.commit()
    print("\n[✓] Full seed data committed successfully!")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed(db)
    except Exception as e:
        db.rollback()
        print(f"[✗] Error: {e}")
        import traceback; traceback.print_exc()
    finally:
        db.close()
