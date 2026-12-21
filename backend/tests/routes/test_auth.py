import pytest
from unittest.mock import patch

from app.core.config import settings
from sqlalchemy.orm import Session




@patch.object(settings, "PUBLIC_REGISTRATION_ENABLED", True)
def test_register_success(client):
    from app.main import app
    from app.core.database import get_db
    from datetime import datetime

    def refresh_side_effect(obj):
        obj.id = 99
        obj.is_active = True
        obj.created_at = datetime(2025, 1, 1)

    mock_db = pytest.importorskip("unittest").mock.MagicMock(spec=Session)
    mock_db.query.return_value.filter.return_value.first.return_value = None
    mock_db.refresh.side_effect = refresh_side_effect

    app.dependency_overrides[get_db] = lambda: mock_db

    # PR-01: aunque el cliente pida un rol privilegiado, el registro público crea un viewer.
    resp = client.post("/auth/register", json={
        "username": "newuser",
        "email": "new@test.com",
        "password": "PassSegura123!",
        "role": "admin",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "newuser"
    assert data["email"] == "new@test.com"
    assert data["role"] == "viewer"
    assert data["id"] == 99

    app.dependency_overrides.clear()


@patch.object(settings, "PUBLIC_REGISTRATION_ENABLED", True)
def test_register_duplicate(client):
    from app.main import app
    from app.core.database import get_db

    existing = pytest.importorskip("unittest").mock.MagicMock()
    existing.username = "existing"

    mock_db = pytest.importorskip("unittest").mock.MagicMock(spec=Session)
    def mock_filter(*args, **kwargs):
        q = pytest.importorskip("unittest").mock.MagicMock()
        q.first.return_value = existing
        return q
    mock_db.query.return_value.filter = mock_filter

    app.dependency_overrides[get_db] = lambda: mock_db

    resp = client.post("/auth/register", json={
        "username": "existing",
        "email": "dup@test.com",
        "password": "PassSegura123!",
    })
    assert resp.status_code == 400
    assert "ya existe" in resp.json()["detail"]

    app.dependency_overrides.clear()


def test_login_success(client, mock_user):
    from app.main import app
    from app.core.database import get_db
    from app.core.auth import hash_password

    mock_user.hashed_password = hash_password("correct_pass")
    mock_db = pytest.importorskip("unittest").mock.MagicMock(spec=Session)
    mock_db.query.return_value.filter.return_value.first.return_value = mock_user

    app.dependency_overrides[get_db] = lambda: mock_db

    resp = client.post("/auth/login", json={
        "username": "testadmin",
        "password": "correct_pass",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "testadmin"

    app.dependency_overrides.clear()


def test_login_invalid_password(client, mock_user):
    from app.main import app
    from app.core.database import get_db
    from app.core.auth import hash_password

    mock_user.hashed_password = hash_password("correct_pass")
    mock_db = pytest.importorskip("unittest").mock.MagicMock(spec=Session)
    mock_db.query.return_value.filter.return_value.first.return_value = mock_user

    app.dependency_overrides[get_db] = lambda: mock_db

    resp = client.post("/auth/login", json={
        "username": "testadmin",
        "password": "wrong_pass",
    })
    assert resp.status_code == 401
    assert "inválidas" in resp.json()["detail"]

    app.dependency_overrides.clear()


def test_login_inactive_user(client, mock_user):
    from app.main import app
    from app.core.database import get_db
    from app.core.auth import hash_password

    mock_user.hashed_password = hash_password("correct_pass")
    mock_user.is_active = False
    mock_db = pytest.importorskip("unittest").mock.MagicMock(spec=Session)
    mock_db.query.return_value.filter.return_value.first.return_value = mock_user

    app.dependency_overrides[get_db] = lambda: mock_db

    resp = client.post("/auth/login", json={
        "username": "testadmin",
        "password": "correct_pass",
    })
    assert resp.status_code == 403
    assert "desactivado" in resp.json()["detail"]

    app.dependency_overrides.clear()


def test_me_authenticated(auth_client):
    resp = auth_client.get("/auth/me")
    assert resp.status_code == 200
    data = resp.json()
    assert data["username"] == "testadmin"
    assert data["role"] == "admin"


def test_me_unauthenticated(client):
    resp = client.get("/auth/me")
    assert resp.status_code == 401


def test_check_authenticated(auth_client):
    resp = auth_client.get("/auth/check")
    assert resp.status_code == 200
    data = resp.json()
    assert data["authenticated"] is True
    assert data["user"]["username"] == "testadmin"


def test_public_registration_is_disabled_by_default(client):
    """PR-51: sin configuración explícita, POST /auth/register no crea cuentas."""
    assert settings.PUBLIC_REGISTRATION_ENABLED is False
    resp = client.post("/auth/register", json={
        "username": "nuevo_viewer", "email": "nuevo@x.pe", "password": "PassSegura123!",
    })
    assert resp.status_code == 403
