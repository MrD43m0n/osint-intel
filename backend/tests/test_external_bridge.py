"""Pruebas del puente external_events -> events (Fase 4).

No requieren PostgreSQL: usan un doble de ``Session`` que emula el
encadenamiento de consultas usado por el servicio.
"""
from datetime import datetime

from app.models.external_event import ExternalEvent
from app.services.external_bridge_service import (
    bridge_external_events,
    _parse_since,
)


class _FakeQuery:
    def __init__(self, rows):
        self._rows = rows

    def filter(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def limit(self, *args, **kwargs):
        return self

    def all(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None


class _FakeDB:
    def __init__(self, external_rows, linked_ids=None):
        self._external = external_rows
        self._linked = [(i,) for i in (linked_ids or [])]
        self.added = []
        self.flushed = 0

    def query(self, *entities):
        if entities and entities[0] is ExternalEvent:
            return _FakeQuery(self._external)
        return _FakeQuery(self._linked)

    def add(self, obj):
        self.added.append(obj)

    def flush(self):
        self.flushed += 1

    def commit(self):
        pass

    def rollback(self):
        pass


def _ext(id_, title="Evento", source="militares", description="desc", event_type=None):
    e = ExternalEvent(source=source, external_id=f"h{id_}", title=title,
                      description=description, event_type=event_type)
    e.id = id_
    return e


def test_dry_run_returns_candidates_without_writing():
    db = _FakeDB([_ext(1), _ext(2)])
    result = bridge_external_events(db, dry_run=True)

    assert result["dry_run"] is True
    assert result["examined"] == 2
    assert result["linked"] == 2
    assert result["skipped"] == 0
    assert len(result["samples"]) == 2
    assert db.added == []
    assert db.flushed == 0


def test_skips_already_linked():
    db = _FakeDB([_ext(1), _ext(2)], linked_ids=[1])
    result = bridge_external_events(db, dry_run=True)

    assert result["skipped"] == 1
    assert result["linked"] == 1


def test_skips_empty_content():
    db = _FakeDB([_ext(3, title="", description="")])
    result = bridge_external_events(db, dry_run=True)

    assert result["skipped"] == 1
    assert result["linked"] == 0


def test_parse_since_handles_iso():
    assert _parse_since("2026-10-01T00:00:00") == datetime(2026, 10, 1)
    assert _parse_since(None) is None
    assert _parse_since("no-es-fecha") is None


def test_bridge_route_is_registered():
    from app.main import app

    paths = app.openapi().get("paths", {})
    assert "/admin/bridge/external-events" in paths
