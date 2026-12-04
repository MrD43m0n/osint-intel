import pytest

from app.core.metrics import MetricsCollector


@pytest.mark.route
def test_metrics_endpoint_returns_prometheus_format(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")

    body = response.text
    assert "# HELP" in body
    assert "# TYPE" in body


@pytest.mark.route
def test_metrics_endpoint_reflects_recorded_requests(client):
    # Generar al menos una request HTTP real para que http_requests_total
    # tenga una serie con valor numérico antes de leer /metrics.
    client.get("/health/live")

    response = client.get("/metrics")
    body = response.text

    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    # Al menos una línea de métrica con un valor numérico (no solo HELP/TYPE).
    data_lines = [
        line for line in body.splitlines()
        if line and not line.startswith("#")
    ]
    assert len(data_lines) > 0
    assert any(line.rsplit(" ", 1)[-1].replace(".", "", 1).lstrip("-").isdigit() for line in data_lines)


@pytest.mark.route
def test_metrics_endpoint_not_rate_limited_or_authenticated(client):
    # No debe requerir Authorization y debe responder incluso con muchas
    # requests seguidas (el middleware de rate limiting lo excluye).
    for _ in range(10):
        response = client.get("/metrics")
        assert response.status_code == 200


@pytest.mark.core
def test_metrics_collector_exposes_pipeline_and_pool_metrics():
    collector = MetricsCollector()
    collector.record_request("GET", "/fake", 200, 12.3)
    collector.record_pipeline("nlp", success=True)
    collector.record_pipeline("risk", success=False)

    output = collector.export_prometheus().decode("utf-8")

    assert "pipeline_items_total" in output
    assert "db_pool_size" in output
