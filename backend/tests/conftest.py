import os

os.environ.setdefault("ENV", "testing")
os.environ.setdefault("DATABASE_URL", "postgresql://osint:osint@localhost:5433/osint_db_test")
os.environ.setdefault("KAFKA_BOOTSTRAP_SERVERS", "")
# Db 15: la app en desarrollo usa la db 0; los tests no deben compartir sus claves (PR-20).
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_SECRET", "test_secret_not_for_production")
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("INGESTION_ENABLED", "false")
os.environ.setdefault("ADMIN_USERNAME", "admin")
os.environ.setdefault("ADMIN_PASSWORD", "admin123")
os.environ.setdefault("API_KEY", "")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest
from unittest.mock import MagicMock
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.user import User


def exigir_base_de_prueba(url: str) -> None:
    """Las pruebas de integración terminan con drop_all: solo se admite una base de prueba.

    El nombre debe llevar «test» como palabra (osint_db_test, osint_test_db, osint_estudio_test).
    """
    nombre = make_url(url).database or ""
    if "test" not in nombre.lower().split("_"):
        raise RuntimeError(
            f"Base '{nombre}' rechazada: las pruebas borran todas las tablas. "
            "Usa una base cuyo nombre incluya 'test', por ejemplo osint_db_test."
        )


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


# ── Integration Test Fixtures (require real PostgreSQL) ──

@pytest.fixture(scope="session")
def integration_engine():
    """Create a test database engine for integration tests."""
    db_url = os.environ.get("DATABASE_URL", "postgresql://osint:osint@localhost:5433/osint_db_test")
    exigir_base_de_prueba(db_url)
    engine = create_engine(db_url, echo=False)
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def setup_test_db(integration_engine):
    """Create all tables in the test database."""
    Base.metadata.create_all(bind=integration_engine)
    yield
    Base.metadata.drop_all(bind=integration_engine)


@pytest.fixture
def db_session(integration_engine, setup_test_db):
    """Create a transactional session for each integration test."""
    connection = integration_engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection)()

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def auth_headers():
    """Get auth headers for integration tests."""
    from app.core.auth import create_access_token
    from app.core.database import SessionLocal
    from app.core.auth import hash_password

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.username == "test_integ_admin").first()
        if not user:
            user = User(
                username="test_integ_admin",
                email="test_integ@test.com",
                hashed_password=hash_password("test123"),
                role="admin",
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        token = create_access_token(user)
        return {"Authorization": f"Bearer {token}"}
    finally:
        db.close()


def pytest_collection_modifyitems(config, items):
    """Hermeticidad de la suite (PR-20).

    - `hf_model`: tests que necesitan el modelo de HuggingFace en caché. Se omiten salvo
      OSINT_HF_MODELS=1 (antes descargaban el modelo o se colgaban sin red).
    - `e2e` (tests/test_e2e.py): requieren un servidor vivo en API_BASE y escriben datos.
      Se omiten salvo OSINT_E2E=1.
    """
    import pytest as _pytest

    run_hf = os.environ.get("OSINT_HF_MODELS") == "1"
    run_e2e = os.environ.get("OSINT_E2E") == "1"
    skip_hf = _pytest.mark.skip(reason="requiere modelo HuggingFace en caché: definir OSINT_HF_MODELS=1")
    skip_e2e = _pytest.mark.skip(reason="requiere servidor vivo en API_BASE: definir OSINT_E2E=1")

    for item in items:
        if "hf_model" in item.keywords and not run_hf:
            item.add_marker(skip_hf)
        if item.path.name == "test_e2e.py" and not run_e2e:
            item.add_marker(skip_e2e)
