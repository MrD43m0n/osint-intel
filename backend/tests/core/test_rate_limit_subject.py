"""PR-54: cupo por usuario autenticado y sondas de salud fuera del limitador."""
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core import rate_limiter as rl
from app.core.auth import create_access_token
from app.models.user import User


@pytest.fixture(autouse=True)
def _limiter_on(monkeypatch):
    # tests/conftest.py fija RATE_LIMIT_ENABLED=false; estos tests necesitan el limitador activo.
    monkeypatch.setattr(rl.settings, "RATE_LIMIT_ENABLED", True)


def _token(user_id, token_type="access"):
    return create_access_token(User(id=user_id, username=f"u{user_id}", role="viewer"), token_type=token_type)


def _app():
    app = FastAPI()
    app.middleware("http")(rl.rate_limit_middleware)

    @app.get("/health/ready")
    def ready():
        return {"ok": True}

    @app.get("/kpis")
    def kpis():
        return {"ok": True}

    @app.get("/sismos/reportes")
    def sismos():
        return {"ok": True}

    return app


def _keys_for(requests):
    seen = []

    def fake_check(key, max_req, window):
        seen.append((key, max_req))
        return True

    client = TestClient(_app())
    with patch.object(rl.rate_limiter, "check", side_effect=fake_check):
        for path, headers in requests:
            assert client.get(path, headers=headers).status_code == 200
    return seen


def test_two_users_behind_same_ip_get_separate_buckets():
    seen = _keys_for([
        ("/kpis", {"Authorization": f"Bearer {_token(1)}"}),
        ("/kpis", {"Authorization": f"Bearer {_token(2)}"}),
    ])
    keys = [k for k, _ in seen]
    assert keys[0] != keys[1]
    assert keys[0].startswith("mw:default:user:")
    assert seen[0][1] == rl.AUTHENTICATED_LIMITS["default"][0]


def test_anonymous_and_invalid_tokens_fall_back_to_ip():
    seen = _keys_for([
        ("/kpis", {}),
        ("/kpis", {"Authorization": "Bearer basura"}),
        ("/kpis", {"Authorization": f"Bearer {_token(3, token_type='refresh')}"}),
    ])
    assert len({k for k, _ in seen}) == 1
    assert seen[0][0] == "mw:default:testclient"
    assert seen[0][1] == rl.RATE_LIMITS["default"][0]


def test_external_data_uses_authenticated_quota():
    seen = _keys_for([("/sismos/reportes", {"Authorization": f"Bearer {_token(4)}"})])
    assert seen[0][0].startswith("mw:external_data:user:")
    assert seen[0][1] == rl.AUTHENTICATED_LIMITS["external_data"][0]


def test_health_probes_are_not_rate_limited():
    assert _keys_for([("/health/ready", {})]) == []
