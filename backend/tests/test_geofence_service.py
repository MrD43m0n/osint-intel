"""Pruebas del servicio de geocercas (Fase 5).

Cubren la geometría pura (círculo y polígonos con huecos, orden GeoJSON
``[lng, lat]``) y la detección de transiciones con un doble de ``Session``.
"""
import uuid

import pytest

from app.core.config import settings
from app.models.cop import Geofence, GeofenceState, Incident, OwnUnit
from app.services import geofence_service
from app.services.geofence_service import (
    evaluate_geofences,
    parse_geometry,
    point_in_geometry,
)


def test_circle_inside_outside():
    geom = {"type": "circle", "center": [0.0, 0.0], "radius": 1000}
    assert point_in_geometry(0.0, 0.0, geom) is True
    assert point_in_geometry(0.005, 0.005, geom) is True  # ~780 m
    assert point_in_geometry(0.1, 0.1, geom) is False  # ~15 km
    assert point_in_geometry(None, 0.0, geom) is None


def test_polygon_uses_lng_lat_order():
    geom = {
        "type": "Polygon",
        "coordinates": [[[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0], [0.0, 0.0]]],
    }
    assert point_in_geometry(1.0, 1.0, geom) is True
    assert point_in_geometry(3.0, 3.0, geom) is False


def test_polygon_with_hole_excludes_interior():
    geom = {
        "type": "Polygon",
        "coordinates": [
            [[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0], [0.0, 0.0]],
            [[1.0, 1.0], [3.0, 1.0], [3.0, 3.0], [1.0, 3.0], [1.0, 1.0]],
        ],
    }
    assert point_in_geometry(0.5, 0.5, geom) is True
    assert point_in_geometry(2.0, 2.0, geom) is False


def test_multipolygon():
    geom = {
        "type": "MultiPolygon",
        "coordinates": [
            [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 0.0]]],
            [[[10.0, 10.0], [11.0, 10.0], [11.0, 11.0], [10.0, 10.0]]],
        ],
    }
    assert point_in_geometry(0.2, 0.2, geom) is True
    assert point_in_geometry(10.2, 10.2, geom) is True
    assert point_in_geometry(5.0, 5.0, geom) is False


def test_parse_geometry_invalid_returns_none():
    assert parse_geometry("{no-json") is None
    assert parse_geometry('[1,2,3]') is None
    assert parse_geometry('{"type":"circle"}') == {"type": "circle"}


class _FakeQuery:
    def __init__(self, rows):
        self._rows = rows

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return self._rows


class _FakeDB:
    def __init__(self, geofences, incidents, units, states=None):
        self._geofences = geofences
        self._incidents = incidents
        self._units = units
        self._states = states or []
        self.added = []

    def query(self, *entities):
        entity = entities[0] if entities else None
        if entity is Geofence:
            return _FakeQuery(self._geofences)
        if entity is GeofenceState:
            return _FakeQuery(self._states)
        if entity is Incident:
            return _FakeQuery(self._incidents)
        if entity is OwnUnit:
            return _FakeQuery(self._units)
        return _FakeQuery([])

    def add(self, obj):
        self.added.append(obj)

    def commit(self):
        for obj in self.added:
            if isinstance(obj, GeofenceState):
                self._states.append(obj)
        self.added = []


def _incident(lat, lng):
    inc = Incident()
    inc.id = uuid.uuid4()
    inc.lat = lat
    inc.lng = lng
    return inc


def _geofence(entry=False, exit_=False):
    gf = Geofence(name="Zona", geofence_type="circle")
    gf.id = uuid.uuid4()
    gf.geometry = '{"type":"circle","center":[0.0,0.0],"radius":2000}'
    gf.is_active = True
    gf.alert_on_entry = entry
    gf.alert_on_exit = exit_
    return gf


def test_first_observation_does_not_alert():
    gf = _geofence(entry=True)
    db = _FakeDB([gf], [_incident(0.0, 0.0)], [])
    result = evaluate_geofences(db, broadcast=False)
    assert result["checked"] == 1
    assert result["transitions"] == 0
    assert result["alerts"] == []
    assert len(db._states) == 1


def test_transition_emits_alert_when_enabled(monkeypatch):
    monkeypatch.setattr(settings, "GEOFENCE_ALERTS_ENABLED", True)
    gf = _geofence(entry=False, exit_=True)
    first = _incident(0.0, 0.0)  # dentro
    db = _FakeDB([gf], [first], [])
    evaluate_geofences(db, broadcast=False)  # registra estado inside=True

    first.lat, first.lng = 40.0, 40.0  # fuera
    result = evaluate_geofences(db, broadcast=False)

    assert result["transitions"] == 1
    assert len(result["alerts"]) == 1
    assert result["alerts"][0]["direction"] == "exit"


def test_transition_without_flag_does_not_alert(monkeypatch):
    monkeypatch.setattr(settings, "GEOFENCE_ALERTS_ENABLED", True)
    gf = _geofence(entry=False, exit_=False)
    inc = _incident(0.0, 0.0)
    db = _FakeDB([gf], [inc], [])
    evaluate_geofences(db, broadcast=False)

    inc.lat, inc.lng = 40.0, 40.0
    result = evaluate_geofences(db, broadcast=False)

    assert result["transitions"] == 1
    assert result["alerts"] == []


def test_evaluate_route_is_registered():
    from app.main import app

    paths = app.openapi().get("paths", {})
    assert "/admin/geofences/evaluate" in paths
