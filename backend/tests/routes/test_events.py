from datetime import datetime
from unittest.mock import MagicMock


DT = datetime(2025, 1, 1, 12, 0, 0)


def _make_event(id=1):
    ev = MagicMock()
    ev.id = id
    ev.type = "security"
    ev.title = "Test event"
    ev.summary = "Event summary"
    ev.location = "Lima"
    ev.region = "Lima"
    ev.district = "Miraflores"
    ev.source = "news"
    ev.severity = "high"
    ev.status = "active"
    ev.risk_score = 0.75
    ev.risk_level = "high"
    ev.mentions_count = 5
    ev.source_diversity = 3
    ev.spike_score = 0.0
    ev.is_spike = False
    ev.entities = {}
    ev.narrative = ""
    ev.created_at = DT
    ev.last_updated_at = DT
    return ev


def test_events_requires_auth(client):
    resp = client.get("/events")
    assert resp.status_code == 401


def test_list_events(auth_client, mock_db):
    mock_query = mock_db.query.return_value
    mock_query.count.return_value = 1
    mock_query.order_by.return_value.offset.return_value.limit.return_value.all.return_value = [_make_event()]

    resp = auth_client.get("/events")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert len(data["events"]) == 1
    assert data["events"][0]["title"] == "Test event"


def test_get_event_locations(client):
    # events/locations router has Depends(get_current_user) via router prefix
    resp = client.get("/events/locations")
    assert resp.status_code == 401


def test_get_event_not_found_returns_404(auth_client, mock_db):
    """PR-61: antes devolvía None y la validación del response_model daba 500."""
    mock_db.query.return_value.filter.return_value.first.return_value = None
    assert auth_client.get("/events/999999").status_code == 404
