def test_health_no_db(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("ok", "degraded")
    assert "database" in data["services"]
    assert "redis" in data["services"]
    assert "uptime_seconds" in data


def test_health_live(client):
    resp = client.get("/health/live")
    assert resp.status_code == 200
    assert resp.json() == {"status": "alive"}


def test_health_ready(client):
    resp = client.get("/health/ready")
    data = resp.json()
    assert data["status"] in ("ready", "not_ready")
    assert "database" in data["services"]
    assert "redis" in data["services"]
    # PR-23: el código HTTP refleja el estado real (200 listo, 503 no listo).
    assert resp.status_code == (200 if data["status"] == "ready" else 503)


def test_health_ready_returns_503_when_db_down(client):
    from unittest.mock import patch

    down = {"status": "error", "detail": "connection refused en db.interno:5432"}
    with patch("app.routes.health._check_db", return_value=down), \
         patch("app.routes.health._check_redis", return_value={"status": "ok"}):
        resp = client.get("/health/ready")
    assert resp.status_code == 503
    assert resp.json()["status"] == "not_ready"
    # No se expone el detalle del error (host, puerto).
    assert "db.interno" not in resp.text
    assert resp.json()["services"]["database"] == {"status": "error"}


def test_health_ready_returns_200_when_all_ok(client):
    from unittest.mock import patch

    with patch("app.routes.health._check_db", return_value={"status": "ok"}), \
         patch("app.routes.health._check_redis", return_value={"status": "ok"}):
        resp = client.get("/health/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"
