"""Regresiones de seguridad del Lote 1 (revisión de salida a producción, PW-R01).

Cubren: PR-02 (SITREP/C2 sin auth), PR-07 (escrituras sin rol), PR-10 (refresh como access),
PR-12 (rate limiter fail-open), PR-13 (lockout de login), PR-45 (id no UUID).
No dependen de datos en la base: las comprobaciones de rol usan dependency_overrides.
"""
import uuid
from unittest.mock import patch

import pytest

from app.core.auth import create_refresh_token, get_current_user
from app.core.rate_limiter import (
    InMemoryRateLimiter, RedisRateLimiter, check_login_failed_limit,
    record_login_failure, reset_login_failures, RATE_LIMITS,
)
from app.main import app
from app.models.user import User


def _user(role: str) -> User:
    return User(id=1000, username=f"qa_{role}", email=f"{role}@test.local", role=role,
                hashed_password="x", is_active=True)


@pytest.fixture
def as_user():
    """Fija el usuario autenticado para la petición y lo limpia al terminar."""
    def _set(role: str):
        app.dependency_overrides[get_current_user] = lambda: _user(role)
    yield _set
    app.dependency_overrides.pop(get_current_user, None)


# ─── PR-02: SITREP y C2 exigen autenticación ─────────────────────────────

@pytest.mark.parametrize("method,path", [
    ("get", "/sitrep/reports"),
    ("get", "/c2/tasks"),
    ("delete", f"/sitrep/watchlists/{uuid.uuid4()}"),
    ("patch", f"/c2/tasks/{uuid.uuid4()}"),
])
def test_sitrep_and_c2_require_auth(client, method, path):
    resp = getattr(client, method)(path)
    assert resp.status_code == 401


# ─── PR-07: viewer lee pero no escribe ────────────────────────────────────

@pytest.mark.parametrize("method,path", [
    ("delete", f"/c2/layers/{uuid.uuid4()}"),
    ("delete", f"/c2/incidents/{uuid.uuid4()}"),
    ("patch", f"/c2/tasks/{uuid.uuid4()}"),
    ("delete", f"/sitrep/watchlists/{uuid.uuid4()}"),
    ("post", "/ml/classify"),
])
def test_viewer_cannot_write(client, as_user, method, path):
    as_user("viewer")
    kwargs = {} if method == "delete" else {"json": {}}
    resp = getattr(client, method)(path, **kwargs)
    assert resp.status_code == 403
    assert "analyst" in resp.json()["detail"]


def test_analyst_passes_write_guard(as_user):
    """El analyst supera el guardia: la petición llega al handler. Lo que devuelva el handler
    (404, 500 por BD de prueba...) no importa aquí; solo que no sea 401/403 del guardia."""
    from fastapi.testclient import TestClient
    as_user("analyst")
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.delete(f"/c2/layers/{uuid.uuid4()}")
    assert resp.status_code not in (401, 403)


def test_viewer_can_read(as_user):
    from fastapi.testclient import TestClient
    as_user("viewer")
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/sitrep/reports")
    assert resp.status_code not in (401, 403)


def test_ml_train_requires_admin(client, as_user):
    as_user("analyst")
    resp = client.post("/ml/train", json={"examples": []})
    assert resp.status_code == 403
    assert "admin" in resp.json()["detail"]


def test_ingest_demo_requires_admin(client, as_user):
    as_user("analyst")
    resp = client.post("/raw-items/ingest-demo")
    assert resp.status_code == 403


# ─── PR-10: un refresh token no es un access token ───────────────────────

def test_refresh_token_rejected_as_access(client):
    refresh = create_refresh_token(_user("admin"))
    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {refresh}"})
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Tipo de token inválido"


# ─── PR-45: id no UUID devuelve 422, no 500 ──────────────────────────────

def test_delete_file_invalid_uuid_is_422(client, as_user):
    as_user("admin")
    resp = client.delete("/files/999999")
    assert resp.status_code == 422


# ─── PR-12: si Redis cae, el límite se aplica en memoria (no se abre) ───

def test_rate_limiter_falls_back_to_memory_when_redis_down():
    limiter = RedisRateLimiter()
    key = f"test:fallback:{uuid.uuid4()}"
    with patch.object(RedisRateLimiter, "_get_client", return_value=None):
        assert limiter.check(key, 2, 60) is True
        assert limiter.check(key, 2, 60) is True
        assert limiter.check(key, 2, 60) is False  # antes: siempre True (fail-open)


def test_inmemory_reset_clears_bucket():
    limiter = InMemoryRateLimiter()
    limiter.check("k", 1, 60)
    assert limiter.check("k", 1, 60) is False
    limiter.reset("k")
    assert limiter.check("k", 1, 60) is True


# ─── PR-13: el lockout cuenta solo fallos y se limpia con un login correcto ─

@pytest.fixture
def redis_down():
    with patch.object(RedisRateLimiter, "_get_client", return_value=None):
        yield


def test_login_check_does_not_count_attempts(redis_down):
    user, ip = f"qa_user_{uuid.uuid4()}", "10.0.0.1"
    # Consultar el estado no incrementa el contador (antes cada consulta sumaba).
    for _ in range(10):
        assert check_login_failed_limit(user, ip) is True


def test_login_blocked_after_max_failures(redis_down):
    user, ip = f"qa_user_{uuid.uuid4()}", "10.0.0.2"
    max_req, _ = RATE_LIMITS["login_failed"]
    for _ in range(max_req):
        record_login_failure(user, ip)
    assert check_login_failed_limit(user, ip) is False


def test_successful_login_resets_failures(redis_down):
    user, ip = f"qa_user_{uuid.uuid4()}", "10.0.0.3"
    max_req, _ = RATE_LIMITS["login_failed"]
    for _ in range(max_req - 1):
        record_login_failure(user, ip)
    assert check_login_failed_limit(user, ip) is True
    reset_login_failures(user, ip)
    for _ in range(max_req):
        record_login_failure(user, ip)
    assert check_login_failed_limit(user, ip) is False
