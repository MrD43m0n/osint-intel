from datetime import datetime
from unittest.mock import MagicMock


DT = datetime(2025, 1, 1, 12, 0, 0)


def test_alerts_requires_auth(client):
    resp = client.get("/alerts")
    assert resp.status_code == 401


def _make_alert(id=1, severity="high", status="active", risk_score=0.85):
    alert = MagicMock()
    alert.id = id
    alert.event_id = 42
    alert.severity = severity
    alert.status = status
    alert.message = f"Alert {id}"
    alert.risk_score = risk_score
    alert.created_at = DT
    alert.reviewed_at = None
    return alert


def _setup_alert_mock(mock_db, alerts):
    q = mock_db.query.return_value
    f = q.filter.return_value
    for m in (f, f.filter.return_value):
        m.count.return_value = len(alerts)
        m.order_by.return_value.offset.return_value.limit.return_value.all.return_value = alerts


def test_list_alerts(auth_client, mock_db):
    _setup_alert_mock(mock_db, [_make_alert()])

    resp = auth_client.get("/alerts")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert len(data["alerts"]) == 1
    assert data["alerts"][0]["severity"] == "high"
    assert data["alerts"][0]["message"] == "Alert 1"


def test_alerts_filter_by_severity(auth_client, mock_db):
    _setup_alert_mock(mock_db, [_make_alert(id=2, severity="critical", risk_score=0.95)])

    resp = auth_client.get("/alerts?severity=critical")
    assert resp.status_code == 200
    data = resp.json()
    assert data["alerts"][0]["severity"] == "critical"
