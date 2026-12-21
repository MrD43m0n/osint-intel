"""Integration tests - require real PostgreSQL database."""
import pytest
from unittest.mock import patch
from app.core.config import settings

from app.models.event import Event
from app.models.user import User
from app.models.audit_log import AuditLog
from app.core.auth import hash_password


pytestmark = pytest.mark.integration


class TestEventIntegration:
    """Test Event model with real database."""

    def test_create_event(self, db_session):
        event = Event(
            title="Test Event - Sismo Lima",
            type="sismo",
            summary="Sismo de prueba en Lima",
            location="Lima",
            region="Lima",
            district="Miraflores",
            risk_score=0.65,
            risk_level="medio",
            mentions_count=5,
            source_diversity=2,
            embedding="[0.1, 0.2, 0.3]",
        )
        db_session.add(event)
        db_session.commit()
        db_session.refresh(event)

        assert event.id is not None
        assert event.title == "Test Event - Sismo Lima"
        assert event.risk_level == "medio"

    def test_event_indexes(self, db_session):
        event = Event(
            title="Index Test",
            type="protesta",
            risk_level="alto",
            risk_score=0.8,
            location="Arequipa",
        )
        db_session.add(event)
        db_session.commit()

        from sqlalchemy import text
        result = db_session.execute(text(
            "SELECT indexname FROM pg_indexes WHERE tablename = 'events'"
        )).fetchall()
        index_names = [r[0] for r in result]
        assert len(index_names) > 0

    def test_event_embedding_storage(self, db_session):
        emb = "[0.1, 0.2, 0.3, 0.4]"
        event = Event(
            title="Embedding Test",
            type="otro",
            embedding=emb,
        )
        db_session.add(event)
        db_session.commit()
        db_session.refresh(event)

        assert event.embedding == emb


class TestUserIntegration:
    """Test User model with real database."""

    def test_create_user(self, db_session):
        user = User(
            username="integration_test_user",
            email="integ@test.com",
            hashed_password=hash_password("testpass123"),
            role="analyst",
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)

        assert user.id is not None
        assert user.username == "integration_test_user"
        assert user.role == "analyst"

    def test_user_role_constraint(self, db_session):
        user = User(
            username="role_test_user",
            email="role@test.com",
            hashed_password=hash_password("testpass"),
            role="viewer",
        )
        db_session.add(user)
        db_session.commit()
        assert user.role in ("admin", "analyst", "viewer")


class TestHealthEndpoint:
    """Test health endpoints."""

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data

    def test_health_detailed(self, client):
        # /health/detailed ya no existe; el endpoint vigente es /health (PR-20: test obsoleto).
        response = client.get("/health")
        assert response.status_code in (200, 503)


class TestAuthEndpoints:
    """Test auth flow."""

    @patch.object(settings, "PUBLIC_REGISTRATION_ENABLED", True)
    def test_register_and_login(self, client):
        register_data = {
            "username": "integ_authtest",
            "email": "authtest@integ.com",
            "password": "SecurePass123!",
        }
        reg_resp = client.post("/auth/register", json=register_data)
        assert reg_resp.status_code == 200

        login_data = {
            "username": "integ_authtest",
            "password": "SecurePass123!",
        }
        login_resp = client.post("/auth/login", json=login_data)
        assert login_resp.status_code == 200
        tokens = login_resp.json()
        assert "access_token" in tokens

    def test_login_wrong_password(self, client):
        login_data = {
            "username": "nonexistent_user",
            "password": "wrong",
        }
        resp = client.post("/auth/login", json=login_data)
        assert resp.status_code == 401
