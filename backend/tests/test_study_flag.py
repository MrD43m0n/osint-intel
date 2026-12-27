"""Bandera STUDY_MODULE_ENABLED del módulo de indicadores del estudio (etapa 1).

Cada caso usa una aplicación FastAPI nueva para que la bandera no dependa del orden de importación de main.
"""
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import get_current_user
from app.core.config import Settings
from app.routes.study import register_study_routes


def _client(enabled: bool, authenticated: bool = True) -> TestClient:
    app = FastAPI()
    register_study_routes(app, enabled=enabled)
    if authenticated:
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
            id=1, username="tester", role="analyst", is_active=True
        )
    return TestClient(app)


def _study_paths(client: TestClient) -> set[str]:
    # El esquema OpenAPI lista las rutas reales, también las de routers anidados.
    return {p for p in client.app.openapi()["paths"] if p.startswith("/study")}


def test_flag_is_off_by_default():
    assert Settings.model_fields["STUDY_MODULE_ENABLED"].default is False


def test_disabled_exposes_only_status_with_enabled_false():
    client = _client(enabled=False)
    res = client.get("/study/status")
    assert res.status_code == 200
    assert res.json() == {"enabled": False, "version": "1.0.0"}
    assert _study_paths(client) == {"/study/status"}


def test_enabled_reports_true_and_keeps_status_route():
    client = _client(enabled=True)
    res = client.get("/study/status")
    assert res.status_code == 200
    assert res.json()["enabled"] is True
    assert "/study/status" in _study_paths(client)


def test_status_requires_authentication():
    client = _client(enabled=False, authenticated=False)
    assert client.get("/study/status").status_code == 401
