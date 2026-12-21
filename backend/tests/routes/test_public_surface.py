"""PR-57 y PR-68: superficie pública reducida y permisos de viewer."""
import pytest

from app.core.auth import get_current_user
from app.main import app


@pytest.mark.parametrize("path", [
    "/dashboard/resumen",
    "/mapa/marcadores",
    "/sismos/reportes",
    "/cnat/eventos",
    "/noticias/",
    "/bomberos/incidents",
    "/militares/",
    "/datacrim/years",
    "/sutran/alertas",
])
def test_data_routes_require_auth(client, path):
    assert client.get(path).status_code == 401


def test_uploads_are_not_served_statically(client):
    """PR-57: los adjuntos se descargan con sesión (GET /files/{id}/download), no por URL estática."""
    assert client.get("/uploads/anything.txt").status_code == 404


@pytest.fixture
def as_viewer(client, mock_viewer_user, mock_db):
    from app.core.database import get_db
    app.dependency_overrides[get_current_user] = lambda: mock_viewer_user
    app.dependency_overrides[get_db] = lambda: mock_db
    yield client
    app.dependency_overrides.clear()


def test_viewer_cannot_call_ai(as_viewer):
    resp = as_viewer.post("/ai/query", json={"query": "incidentes activos"})
    assert resp.status_code == 403


def test_viewer_cannot_upload_files(as_viewer):
    resp = as_viewer.post("/files/upload", files={"file": ("a.txt", b"hola", "text/plain")})
    assert resp.status_code == 403
