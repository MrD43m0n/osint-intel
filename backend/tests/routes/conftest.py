"""Aislamiento de los límites de peticiones para los tests de rutas.

Los contadores del rate limiter viven en Redis y persisten entre ejecuciones de la suite:
sin esto, una segunda corrida dentro de la ventana (p. ej. 60 s) recibe 429 en vez de la
respuesta que el test espera. Se borran antes de cada test; los contadores de la ventana
actual son los que importan. Ver QA-3 en docs/audit/22_PRODUCTION_READINESS.md.
"""
import pytest

# (clave, ventana en segundos) para TestClient, que usa la IP "testclient".
_TEST_CLIENT_KEYS = [
    ("login:testclient", 60),
    ("mw:login:testclient", 60),
    ("register:testclient", 600),
    ("mw:register:testclient", 600),
    ("mw:default:testclient", 60),
    ("mw:external_data:testclient", 60),
    ("mw:public:testclient", 60),
    ("mw:ingest:testclient", 60),
    ("mw:password_change:testclient", 300),
    ("ingest-demo", 60),
    ("ingest-stream", 60),
    ("ingest-real", 60),
    ("seed-risk-demo", 300),
]


@pytest.fixture(autouse=True)
def _reset_test_client_rate_limits():
    from app.core.rate_limiter import rate_limiter
    for key, window in _TEST_CLIENT_KEYS:
        rate_limiter.reset(key, window)
    yield
