"""`POST /raw-items/ingest-demo` procesa los ítems con las funciones reales (PR-75; antes, 500)."""
import numpy as np

from app.core.database import get_db
from app.main import app
from app.routes import raw_items
from app.services import event_engine


def test_ingest_demo_creates_events(client, override_auth, db_session, monkeypatch):
    app.dependency_overrides[get_db] = lambda: db_session
    monkeypatch.setattr(raw_items.rate_limiter, "check", lambda *a, **k: True)
    monkeypatch.setattr(
        event_engine, "get_embedding",
        lambda text: np.random.default_rng(len(text)).normal(size=384),
    )

    response = client.post("/raw-items/ingest-demo")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["raw_items_created"] == 10
    assert body["events_processed"] == 10
