"""
Seed script to populate initial C2 data: critical assets, geofences, own units, layers.
Run: python seed_c2_data.py
"""
import sys
import os
import uuid

from app.utils.time_utils import utcnow

sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.cop import (
    CriticalAsset, OwnUnit, Geofence, OperationalLayer, RouteImpact,
)
from app.models.c2_graph import Entity

def seed():
    db = SessionLocal()
    try:
        # ── Critical Assets ──────────────────────────────────────
        assets = [
            # Hospitals
            CriticalAsset(id=uuid.uuid4(), asset_type="hospital", name="Hospital Nacional Dos de Mayo", sub_type="hospital_general", lat=-12.0583, lng=-77.0342, region="lima", status="operativo", tags=["salud", "emergencia"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="hospital", name="Hospital Cayetano Heredia", sub_type="hospital_general", lat=-12.0833, lng=-77.0500, region="lima", status="operativo", tags=["salud"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="hospital", name="Hospital Regional de Ica", sub_type="hospital_regional", lat=-14.0700, lng=-75.7300, region="ica", status="operativo", tags=["salud"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="hospital", name="Hospital Regional de Arequipa", sub_type="hospital_regional", lat=-16.3988, lng=-71.5369, region="arequipa", status="operativo"),
            CriticalAsset(id=uuid.uuid4(), asset_type="hospital", name="Hospital Belén de Trujillo", sub_type="hospital_regional", lat=-8.1117, lng=-79.0288, region="la_libertad", status="operativo"),

            # Police stations
            CriticalAsset(id=uuid.uuid4(), asset_type="comisaria", name="Comisaría San Juan de Lurigancho", sub_type="comisaria", lat=-12.0000, lng=-76.9500, region="lima", status="operativo", tags=["seguridad"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="comisaria", name="Comisaría Villa El Salvador", sub_type="comisaria", lat=-12.2167, lng=-76.9333, region="lima", status="operativo"),
            CriticalAsset(id=uuid.uuid4(), asset_type="comisaria", name="Comisaría Callao", sub_type="comisaria", lat=-12.0667, lng=-77.1500, region="callao", status="operativo"),

            # Military bases
            CriticalAsset(id=uuid.uuid4(), asset_type="base_militar", name="Cuartel General del Ejército - Lima", sub_type="base_ejercito", lat=-12.0464, lng=-77.0428, region="lima", status="operativo", tags=["defensa"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="base_militar", name="Base Naval del Callao", sub_type="base_naval", lat=-12.0333, lng=-77.1333, region="callao", status="operativo"),

            # Airports
            CriticalAsset(id=uuid.uuid4(), asset_type="aeropuerto", name="Aeropuerto Internacional Jorge Chávez", sub_type="aeropuerto_internacional", lat=-12.0219, lng=-77.1144, region="callao", status="operativo", capacity="alto", tags=["transporte", "critico"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="aeropuerto", name="Aeropuerto Rodríguez Ballón - Arequipa", sub_type="aeropuerto_nacional", lat=-16.3411, lng=-71.5831, region="arequipa", status="operativo"),
            CriticalAsset(id=uuid.uuid4(), asset_type="aeropuerto", name="Aeropuerto Capitán FAP Renán Elías Olivera - Pisco", sub_type="aeropuerto_nacional", lat=-13.7449, lng=-76.2203, region="ica", status="operativo"),

            # Ports
            CriticalAsset(id=uuid.uuid4(), asset_type="puerto", name="Puerto del Callao", sub_type="puerto_comercial", lat=-12.0400, lng=-77.1300, region="callao", status="operativo", capacity="alto", tags=["logistica", "critico"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="puerto", name="Puerto de Matarani", sub_type="puerto_comercial", lat=-17.0000, lng=-72.1000, region="arequipa", status="operativo"),

            # Power plants
            CriticalAsset(id=uuid.uuid4(), asset_type="central_electrica", name="Central Hidroeléctrica del Mantaro", sub_type="hidroelectrica", lat=-12.0833, lng=-74.5500, region="junin", status="operativo", tags=["energia", "critico"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="central_electrica", name="Central Térmica de Ventanilla", sub_type="termica", lat=-11.8667, lng=-77.1333, region="callao", status="operativo"),

            # Bridges
            CriticalAsset(id=uuid.uuid4(), asset_type="puente", name="Puente de la Unidad Nacional - Panamericana Norte", sub_type="puente_vial", lat=-11.9500, lng=-77.0667, region="lima", status="operativo", tags=["transporte", "critico"]),
            CriticalAsset(id=uuid.uuid4(), asset_type="puente", name="Puente Quiñones - Panamericana Sur", sub_type="puente_vial", lat=-12.1500, lng=-76.9833, region="lima", status="operativo"),

            # Telecom
            CriticalAsset(id=uuid.uuid4(), asset_type="antena_comunicacion", name="Antena Principal - Lima Centro", sub_type="telecomunicaciones", lat=-12.0500, lng=-77.0333, region="lima", status="operativo", tags=["comunicaciones"]),
        ]

        for asset in assets:
            existing = db.query(CriticalAsset).filter(CriticalAsset.name == asset.name).first()
            if not existing:
                db.add(asset)
        print(f"  + {len(assets)} critical assets seeded")

        # ── Own Units ────────────────────────────────────────────
        units = [
            OwnUnit(id=uuid.uuid4(), unit_type="patrulla", name="Patrulla Lima Norte", call_sign="PLN-01", status="disponible", lat=-12.0000, lng=-77.0500, region="lima", operator_name="Cabo Ríos", equipment=["radio", "botiquin", "extintor"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="patrulla", name="Patrulla Lima Sur", call_sign="PLS-02", status="disponible", lat=-12.2000, lng=-76.9500, region="lima", operator_name="Sargento Paredes", equipment=["radio", "botiquin"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="vehiculo", name="Camión Logístico 1", call_sign="CL-01", status="disponible", lat=-12.0500, lng=-77.0800, region="lima", capacity="5 ton", equipment=["radio", "gnss"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="dron", name="Dron Reconocimiento 1", call_sign="DR-01", status="disponible", lat=-12.1000, lng=-77.0000, region="lima", equipment=["camara_termica", "radio"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="brigada", name="Brigada Rescate Ica", call_sign="BRI-01", status="disponible", lat=-14.0700, lng=-75.7300, region="ica", operator_name="Teniente Castro", equipment=["radio", "rescate", "botiquin"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="vehiculo", name="Ambulancia Arequipa 1", call_sign="AMB-AR-01", status="disponible", lat=-16.3988, lng=-71.5369, region="arequipa", capacity="emergencia", equipment=["soporte_vital", "radio"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="patrulla", name="Patrulla Callao", call_sign="PC-01", status="disponible", lat=-12.0667, lng=-77.1500, region="callao", operator_name="Oficial Mendoza", equipment=["radio"], last_communication=utcnow()),
            OwnUnit(id=uuid.uuid4(), unit_type="convoy", name="Convoy Logístico Norte", call_sign="CLN-01", status="disponible", lat=-8.1117, lng=-79.0288, region="la_libertad", capacity="10 ton", equipment=["radio", "gnss", "comunicaciones"], last_communication=utcnow()),
        ]

        for unit in units:
            existing = db.query(OwnUnit).filter(OwnUnit.call_sign == unit.call_sign).first()
            if not existing:
                db.add(unit)
        print(f"  + {len(units)} own units seeded")

        # ── Geofences ────────────────────────────────────────────
        geofences = [
            Geofence(id=uuid.uuid4(), name="Zona Metropolitana Lima Centro", geofence_type="seguridad", geometry='{"type":"Polygon","coordinates":[[[-77.10,-12.00],[-77.00,-12.00],[-77.00,-12.10],[-77.10,-12.10],[-77.10,-12.00]]]}', region="lima", is_active=True, color="#3B82F6"),
            Geofence(id=uuid.uuid4(), name="Zona Industrial Callao", geofence_type="industrial", geometry='{"type":"Polygon","coordinates":[[[-77.16,-12.03],[-77.12,-12.03],[-77.12,-12.07],[-77.16,-12.07],[-77.16,-12.03]]]}', region="callao", is_active=True, color="#F97316"),
            Geofence(id=uuid.uuid4(), name="Corredor Vial Panamericana Sur", geofence_type="vial", geometry='{"type":"Polygon","coordinates":[[[-77.00,-12.10],[-76.90,-12.10],[-76.90,-12.30],[-77.00,-12.30],[-77.00,-12.10]]]}', region="lima", is_active=True, alert_on_entry=True, alert_on_exit=True, color="#EAB308"),
            Geofence(id=uuid.uuid4(), name="Zona de Desastre Potencial - Ica", geofence_type="desastre", geometry='{"type":"Polygon","coordinates":[[[-75.80,-13.90],[-75.60,-13.90],[-75.60,-14.10],[-75.80,-14.10],[-75.80,-13.90]]]}', region="ica", is_active=True, color="#EF4444"),
        ]

        for gf in geofences:
            existing = db.query(Geofence).filter(Geofence.name == gf.name).first()
            if not existing:
                db.add(gf)
        print(f"  + {len(geofences)} geofences seeded")

        # ── Route Impacts ─────────────────────────────────────────
        routes = [
            RouteImpact(id=uuid.uuid4(), route_name="Panamericana Sur", route_type="via_nacional", impact_level="bajo", description="Tramo Lima - Ica", affected_from="Lima", affected_to="Ica", geometry='{"type":"LineString","coordinates":[[-77.00,-12.10],[-76.50,-13.00],[-75.73,-14.07]]}'),
            RouteImpact(id=uuid.uuid4(), route_name="Carretera Central", route_type="via_nacional", impact_level="bajo", description="Lima - La Oroya", affected_from="Lima", affected_to="Junín", geometry='{"type":"LineString","coordinates":[[-77.00,-12.05],[-76.50,-11.80],[-75.90,-11.50]]}'),
            RouteImpact(id=uuid.uuid4(), route_name="Panamericana Norte", route_type="via_nacional", impact_level="bajo", description="Lima - Trujillo", affected_from="Lima", affected_to="La Libertad"),
            RouteImpact(id=uuid.uuid4(), route_name="Vía Los Libertadores", route_type="via_nacional", impact_level="bajo", description="San Clemente - Ayacucho", affected_from="Ica", affected_to="Ayacucho"),
        ]

        for r in routes:
            existing = db.query(RouteImpact).filter(RouteImpact.route_name == r.route_name).first()
            if not existing:
                db.add(r)
        print(f"  + {len(routes)} route impacts seeded")

        # ── Operational Layers (seed if not exist) ──────────────
        layers = [
            ("criminalidad", "Criminalidad", "Robos, extorsión, homicidios", "security", "Shield", True, 1, None),
            ("vias_sutran", "Vías / SUTRAN", "Bloqueos, accidentes, restricciones", "transporte", "Route", True, 2, "/api/sutran/alertas"),
            ("sismos_igp", "Sismos / IGP", "Epicentro y magnitud", "desastres", "Activity", True, 3, "/api/sismos/reportes"),
            ("indeci_emergencias", "INDECI / Emergencias", "Daños y damnificados", "desastres", "TriangleAlert", True, 4, "/api/cnat/eventos"),
            ("bomberos", "Bomberos", "Incendios y rescates", "emergencia", "Flame", True, 5, "/api/bomberos/incidents"),
            ("noticias", "Noticias", "Noticias georreferenciadas", "inteligencia", "Newspaper", False, 6, "/api/noticias"),
            ("redes_sociales", "Redes Sociales", "Rumores y protestas", "inteligencia", "MessageCircle", False, 7, None),
            ("clima", "Clima", "Lluvias y riesgo meteorológico", "ambiente", "CloudRain", False, 8, None),
            ("infraestructura_critica", "Infraestructura Crítica", "Hospitales, puentes, aeropuertos", "infraestructura", "Building2", True, 9, None),
            ("unidades_propias", "Unidades Propias", "Patrullas, brigadas, drones", "tactico", "Truck", True, 10, None),
            ("geofences", "Geocercas", "Zonas de seguridad y alerta", "seguridad", "Fence", True, 11, None),
            ("heatmap", "Mapa de Calor", "Concentración de incidentes", "analitica", "Flame", False, 12, None),
            ("rutas_afectadas", "Rutas Afectadas", "Impacto en vías de transporte", "transporte", "Route", True, 13, None),
            ("activos_criticos", "Activos Críticos", "Infraestructura sensible", "infraestructura", "Building2", True, 14, None),
        ]

        for lid, name, desc, cat, icon, enabled, order, endpoint in layers:
            existing = db.query(OperationalLayer).filter(OperationalLayer.id == lid).first()
            if not existing:
                db.add(OperationalLayer(id=lid, name=name, description=desc, category=cat, icon=icon, enabled_by_default=enabled, order=order, source_endpoint=endpoint))
        print(f"  + {len(layers)} operational layers seeded")

        db.commit()
        print("\n✅ Seed completed successfully!")
        print("   - Critical assets: {}".format(db.query(CriticalAsset).count()))
        print("   - Own units: {}".format(db.query(OwnUnit).count()))
        print("   - Geofences: {}".format(db.query(Geofence).count()))
        print("   - Route impacts: {}".format(db.query(RouteImpact).count()))
        print("   - Layers: {}".format(db.query(OperationalLayer).count()))

    except Exception as e:
        db.rollback()
        print(f"❌ Error: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("Seeding C2 data...\n")
    seed()
