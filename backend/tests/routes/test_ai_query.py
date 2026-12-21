"""PR-29: /ai/query respondía siempre 500 (consultaba una tabla `incidents` inexistente)."""
from unittest.mock import patch

import pytest

from app.core.auth import get_current_user
from app.core.database import get_db
from app.main import app
from app.models.cop import Incident
from app.services.rag_service import search_active_incidents


def _incident(title, status, risk):
    return Incident(title=title, status=status, severity="alto", location_text="Lima", risk_score=risk)


def test_search_active_incidents_uses_cop_incidents(db_session):
    db_session.add_all([
        _incident("Abierto bajo", "nuevo", 0.2),
        _incident("Abierto alto", "en_atencion", 0.9),
        _incident("Cerrado", "cerrado", 1.0),
        _incident("Descartado", "descartado", 1.0),
    ])
    db_session.flush()

    result = search_active_incidents(db_session, limit=5)

    titles = [r["title"] for r in result]
    assert titles[:2] == ["Abierto alto", "Abierto bajo"]
    assert "Cerrado" not in titles and "Descartado" not in titles
    assert result[0]["location"] == "Lima"


@pytest.fixture
def real_db_client(client, db_session, mock_user):
    app.dependency_overrides[get_current_user] = lambda: mock_user
    app.dependency_overrides[get_db] = lambda: db_session
    yield client
    app.dependency_overrides.clear()


def test_ai_query_returns_200_with_incidents(real_db_client, db_session):
    db_session.add(_incident("Bloqueo en Panamericana", "nuevo", 0.8))
    db_session.flush()

    with patch("app.services.rag_service.get_embedding", return_value=[0.0] * 384):
        resp = real_db_client.post("/ai/query", json={"query": "incidentes activos en Lima"})

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["incidents_found"] >= 1
    assert any("Bloqueo en Panamericana" in s for s in body["sources"])
