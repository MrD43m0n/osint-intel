import os

os.environ.setdefault("ENV", "testing")
os.environ.setdefault("DATABASE_URL", "postgresql://osint:osint@localhost:5433/osint_db_test")
os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("JWT_SECRET", "test_secret_not_for_production")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("INGESTION_ENABLED", "false")
os.environ.setdefault("ADMIN_USERNAME", "admin")
os.environ.setdefault("ADMIN_PASSWORD", "admin123")
os.environ.setdefault("API_KEY", "")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest
from unittest.mock import MagicMock

from app.models.user import User


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def mock_user():
    user = MagicMock(spec=User)
    user.id = 1
    user.username = "testadmin"
    user.email = "admin@test.com"
    user.role = "admin"
    user.is_active = True
    user.hashed_password = "$2b$12$test"
    return user


@pytest.fixture
def mock_viewer_user():
    user = MagicMock(spec=User)
    user.id = 2
    user.username = "testviewer"
    user.email = "viewer@test.com"
    user.role = "viewer"
    user.is_active = True
    user.hashed_password = "$2b$12$test"
    return user


@pytest.fixture
def override_auth(mock_user):
    from app.main import app
    from app.core.auth import get_current_user
    app.dependency_overrides[get_current_user] = lambda: mock_user
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def override_db(mock_db):
    from app.main import app
    from app.core.database import get_db
    app.dependency_overrides[get_db] = lambda: mock_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    from app.main import app
    from fastapi.testclient import TestClient
    app.dependency_overrides.clear()
    yield TestClient(app)


@pytest.fixture
def auth_client(client, override_auth, override_db):
    return client
