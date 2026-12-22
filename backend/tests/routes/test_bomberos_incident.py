"""PR-69: un incidente de bomberos inexistente responde 404, no 200 con un cuerpo de error."""
from unittest.mock import patch

from app.services import bomberos_service


def test_missing_incident_returns_404(auth_client):
    with patch.object(bomberos_service, "fetch_incidents", return_value=[]), \
            patch("app.services.external_event_service.get_by_external_id", return_value=None):
        resp = auth_client.get("/bomberos/incidents/NO-EXISTE")

    assert resp.status_code == 404
    assert resp.json()["detail"] == "Incident not found"
