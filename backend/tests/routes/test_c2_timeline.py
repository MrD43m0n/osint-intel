"""PR-89: GET /c2/incidents/{id}/timeline devolvía 500 con cualquier actualización (id UUID vs str)."""
import uuid
from datetime import datetime
from types import SimpleNamespace


def test_timeline_devuelve_actualizaciones_con_id_uuid(auth_client, mock_db):
    incident_id = uuid.uuid4()
    update = SimpleNamespace(
        id=uuid.uuid4(),
        action="status_changed",
        description="Confirmado",
        operator="admin",
        previous_severity=None,
        new_severity="alto",
        previous_status="nuevo",
        new_status="confirmado",
        created_at=datetime(2026, 12, 26, 12, 0, 0),
    )
    chain = mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value
    chain.all.return_value = [update]

    resp = auth_client.get(f"/c2/incidents/{incident_id}/timeline")

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == str(update.id)
    assert data[0]["action"] == "status_changed"


def test_timeline_vacio_responde_lista_vacia(auth_client, mock_db):
    chain = mock_db.query.return_value.filter.return_value.order_by.return_value.limit.return_value
    chain.all.return_value = []

    resp = auth_client.get(f"/c2/incidents/{uuid.uuid4()}/timeline")

    assert resp.status_code == 200
    assert resp.json() == []
