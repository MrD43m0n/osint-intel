"""Servicio de geocercas (Fase 5).

Evalúa si entidades con coordenadas (incidentes, unidades propias y,
opcionalmente, eventos) están dentro de las geocercas activas y emite una
alerta ÚNICAMENTE cuando se produce una transición (entrada/salida), usando la
tabla nueva ``cop_geofence_states`` para recordar el último estado conocido.

Geometría soportada (todo GeoJSON con orden ``[lng, lat]``):
  - ``{"type": "circle", "center": [lng, lat], "radius": metros}``
  - ``{"type": "Polygon", "coordinates": [[[lng,lat], ...], [huecos...]]}``
  - ``{"type": "MultiPolygon", "coordinates": [[[[...]]]]}``

Si ``shapely`` está disponible se usa para polígonos; si no, se aplica
ray casting puro (sin dependencias). La funcionalidad de alertas está apagada
por defecto (``GEOFENCE_ALERTS_ENABLED=False``); el seguimiento de estados
siempre es seguro e idempotente.
"""
import json
import math
from typing import Iterable, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.cop import Geofence, GeofenceState, Incident, OwnUnit
from app.utils.time_utils import utcnow

try:  # pragma: no cover - depende del entorno
    from shapely.geometry import Point as _ShapelyPoint, shape as _shapely_shape

    _HAS_SHAPELY = True
except Exception:  # pragma: no cover
    _HAS_SHAPELY = False


_EARTH_RADIUS_M = 6371000.0


def _haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * _EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def parse_geometry(geometry) -> Optional[dict]:
    """Acepta un str JSON o un dict ya resuelto."""
    if geometry is None:
        return None
    if isinstance(geometry, dict):
        return geometry
    try:
        parsed = json.loads(geometry)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _point_in_ring(lng: float, lat: float, ring: list) -> bool:
    """Ray casting sobre un anillo cerrado de ``[lng, lat]``."""
    n = len(ring) if ring else 0
    if n < 3:
        return False
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        denom = (yj - yi) or 1e-12
        if ((yi > lat) != (yj > lat)) and (lng < (xj - xi) * (lat - yi) / denom + xi):
            inside = not inside
        j = i
    return inside


def _point_in_polygon_coords(lng: float, lat: float, polygon: list) -> bool:
    """``polygon`` = [anillo_exterior, hueco1, hueco2, ...]."""
    if not polygon:
        return False
    if not _point_in_ring(lng, lat, polygon[0]):
        return False
    for hole in polygon[1:]:
        if _point_in_ring(lng, lat, hole):
            return False
    return True


def point_in_geometry(lat, lng, geometry) -> Optional[bool]:
    """Devuelve True/False o None si la geometría/entidad no es evaluable."""
    if lat is None or lng is None:
        return None
    geom = parse_geometry(geometry)
    if not geom:
        return None

    gtype = (geom.get("type") or "").lower()
    center = geom.get("center")

    if gtype == "circle" or center is not None:
        if not center or len(center) < 2:
            return None
        try:
            clat, clng = float(center[1]), float(center[0])
            radius = float(geom.get("radius", 1000))
        except (TypeError, ValueError):
            return None
        return _haversine_m(float(lat), float(lng), clat, clng) <= radius

    if _HAS_SHAPELY and gtype in ("polygon", "multipolygon"):
        try:
            return bool(_shapely_shape(geom).covers(_ShapelyPoint(float(lng), float(lat))))
        except Exception:
            return None

    coords = geom.get("coordinates")
    if gtype == "polygon":
        return _point_in_polygon_coords(float(lng), float(lat), coords or [])
    if gtype == "multipolygon":
        for polygon in coords or []:
            if _point_in_polygon_coords(float(lng), float(lat), polygon):
                return True
        return False
    return None


def _iter_entities(db: Session) -> Iterable[tuple]:
    """Genera ``(entity_type, entity_id, lat, lng)`` con coordenadas válidas."""
    incidents = (
        db.query(Incident)
        .filter(Incident.deleted_at.is_(None), Incident.lat.isnot(None), Incident.lng.isnot(None))
        .all()
    )
    for inc in incidents:
        yield ("incident", str(inc.id), inc.lat, inc.lng)

    units = (
        db.query(OwnUnit)
        .filter(OwnUnit.deleted_at.is_(None), OwnUnit.lat.isnot(None), OwnUnit.lng.isnot(None))
        .all()
    )
    for unit in units:
        yield ("unit", str(unit.id), unit.lat, unit.lng)

    if settings.GEOFENCE_EVAL_EVENTS_ENABLED:
        from app.models.event import Event

        events = (
            db.query(Event)
            .filter(Event.lat.isnot(None), Event.lng.isnot(None))
            .all()
        )
        for ev in events:
            yield ("event", str(ev.id), ev.lat, ev.lng)


def _emit_geofence_alert(geofence: Geofence, entity_type: str, entity_id: str, direction: str) -> None:
    from app.services.websocket_manager import ws_manager

    accion = "Entrada" if direction == "entry" else "Salida"
    ws_manager.broadcast_sync(
        {
            "type": "critical_alert.created",
            "data": {
                "title": f"Geocerca: {geofence.name}",
                "message": f"{accion} de {entity_type} {entity_id} en la geocerca '{geofence.name}'",
                "severity": "alto",
                "geofence_id": str(geofence.id),
                "direction": direction,
                "entity_type": entity_type,
                "entity_id": entity_id,
            },
        }
    )


def evaluate_geofences(db: Session, broadcast: bool = True) -> dict:
    """Evalúa todas las geocercas activas y registra transiciones.

    Actualiza ``cop_geofence_states`` (nunca borra) y, si
    ``GEOFENCE_ALERTS_ENABLED`` está activo y la geocerca tiene el flag de
    entrada/salida correspondiente, emite una alerta por cada transición.
    """
    geofences = db.query(Geofence).filter(Geofence.is_active.is_(True)).all()
    entities = list(_iter_entities(db))
    states = {
        (s.geofence_id, s.entity_type, s.entity_id): s
        for s in db.query(GeofenceState).all()
    }

    alerts: list[dict] = []
    checked = 0
    transitions = 0

    for geofence in geofences:
        for entity_type, entity_id, lat, lng in entities:
            inside = point_in_geometry(lat, lng, geofence.geometry)
            if inside is None:
                continue
            checked += 1
            key = (geofence.id, entity_type, entity_id)
            state = states.get(key)
            previous = state.inside if state is not None else None

            if state is None:
                state = GeofenceState(
                    geofence_id=geofence.id,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    inside=inside,
                )
                db.add(state)
                states[key] = state
            else:
                state.inside = inside
                state.updated_at = utcnow()

            if previous is None or previous == inside:
                continue

            transitions += 1
            if inside and geofence.alert_on_entry:
                direction = "entry"
            elif (not inside) and geofence.alert_on_exit:
                direction = "exit"
            else:
                continue

            if not settings.GEOFENCE_ALERTS_ENABLED:
                continue

            alerts.append(
                {
                    "geofence_id": str(geofence.id),
                    "geofence_name": geofence.name,
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "direction": direction,
                }
            )
            if broadcast:
                _emit_geofence_alert(geofence, entity_type, entity_id, direction)

    db.commit()

    return {
        "geofences": len(geofences),
        "entities": len(entities),
        "checked": checked,
        "transitions": transitions,
        "alerts": alerts,
        "alerts_enabled": settings.GEOFENCE_ALERTS_ENABLED,
    }
