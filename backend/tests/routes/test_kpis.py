from unittest.mock import MagicMock


def test_kpis_requires_auth(client):
    resp = client.get("/kpis")
    assert resp.status_code == 401


def test_kpis_returns_data(auth_client, mock_db):
    q = mock_db.query.return_value
    q.group_by.return_value.all.return_value = []
    q.filter.return_value.scalar.return_value = 15
    q.group_by.return_value.all.return_value = []
    q.scalar.return_value = 0.65

    resp = auth_client.get("/kpis")
    assert resp.status_code == 200
    data = resp.json()
    assert "kpis" in data
    assert len(data["kpis"]) == 6
    labels = [k["label"] for k in data["kpis"]]
    assert "Riesgo General" in labels
    assert "Alertas Críticas" in labels
    assert "Eventos Hoy" in labels
    assert "Fuentes Activas" in labels
