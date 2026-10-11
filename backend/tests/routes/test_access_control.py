"""Access-control regression tests (Fase 1 SACCOE).

Verifies: anonymous -> 401, viewer writes -> 403, analyst/admin writes are
allowed past the authorization layer.
"""
import uuid

import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from app.main import app
from app.core.auth import get_current_user, get_db
from app.models.user import User


def _user(role: str, uid: int = 10) -> User:
    u = MagicMock(spec=User)
    u.id = uid
    u.username = f"user_{role}"
    u.email = f"{role}@test.com"
    u.role = role
    u.is_active = True
    u.hashed_password = "$2b$12$test"
    return u


@pytest.fixture
def anon_client():
    app.dependency_overrides.clear()
    yield TestClient(app)
    app.dependency_overrides.clear()


def _client_as(role: str) -> TestClient:
    app.dependency_overrides[get_current_user] = lambda: _user(role)
    app.dependency_overrides[get_db] = lambda: MagicMock()
    return TestClient(app)


def _close():
    app.dependency_overrides.clear()


def test_sitrep_list_requires_auth(anon_client):
    assert anon_client.get("/sitrep/reports").status_code == 401


def test_sitrep_viewer_write_forbidden():
    c = _client_as("viewer")
    try:
        resp = c.post("/sitrep/sources", json={"name": "x", "source_type": "rss"})
        assert resp.status_code == 403
    finally:
        _close()


def test_cop_requires_auth_anonymous(anon_client):
    assert anon_client.get("/c2/kpis").status_code == 401


def test_cop_viewer_delete_forbidden():
    c = _client_as("viewer")
    try:
        resp = c.delete(f"/c2/incidents/{uuid.uuid4()}")
        assert resp.status_code == 403
    finally:
        _close()


def test_cop_analyst_write_passes_authz():
    # With an analyst the authz layer allows the request through; the handler
    # then fails on the MagicMock DB, which is fine for this authorization test.
    c = _client_as("analyst")
    try:
        resp = c.delete(f"/c2/incidents/{uuid.uuid4()}")
        assert resp.status_code != 403
    finally:
        _close()


def test_seed_risk_demo_requires_admin():
    c = _client_as("analyst")
    try:
        assert c.post("/c2/seed-risk-demo").status_code == 403
    finally:
        _close()


def test_files_requires_auth(anon_client):
    assert anon_client.get("/files").status_code == 401


def test_ml_train_requires_admin():
    c = _client_as("viewer")
    try:
        assert c.post("/ml/train", json={"examples": [{"text": "x", "category": "y"}]}).status_code == 403
    finally:
        _close()
