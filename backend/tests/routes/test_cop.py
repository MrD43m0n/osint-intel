from unittest.mock import MagicMock


def test_cop_requires_auth(client):
    resp = client.get("/c2/kpis")
    assert resp.status_code == 401


def test_cop_kpis(auth_client, mock_db):
    q = mock_db.query.return_value
    q.filter.return_value.count.side_effect = [42, 15, 8, 3, 120, 60, 5, 2]

    resp = auth_client.get("/c2/kpis")
    assert resp.status_code == 200
    data = resp.json()
    assert "active_incidents" in data
    assert data["active_incidents"] == 42
    assert "critical_alerts" in data
    assert "new_events_last_hour" in data
    assert "affected_routes" in data
    assert "available_resources" in data
    assert "confirmed_incidents" in data
    assert "evaluating_incidents" in data
    assert "active_hotspots" in data
