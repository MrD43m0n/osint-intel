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


# ── RSK-007: señales base de calidad NLP (clasificador/embeddings) ─────────

@pytest.mark.core
def test_metrics_collector_records_embedding_norm():
    from app.core.metrics import metrics

    metrics.record_embedding_norm(5.42)

    output = metrics.export_prometheus().decode("utf-8")
    assert "nlp_embedding_norm" in output
    assert "nlp_embedding_norm_bucket" in output
    assert "nlp_embedding_norm_sum" in output


@pytest.mark.core
def test_metrics_collector_records_classifier_confidence_by_method():
    from app.core.metrics import metrics

    metrics.record_classifier_confidence(0.87, method="trained")
    metrics.record_classifier_confidence(0.42, method="zero_shot")

    output = metrics.export_prometheus().decode("utf-8")
    assert "nlp_classifier_confidence" in output
    assert 'method="trained"' in output
    assert 'method="zero_shot"' in output


@pytest.mark.service
@pytest.mark.slow
@pytest.mark.hf_model
def test_embedding_service_feeds_embedding_norm_metric_with_real_data():
    """Tras generar un embedding real, /metrics debe reflejar su norma (RSK-007)."""
    from app.core.metrics import metrics
    from app.services.embedding_service import get_embedding

    # Texto único para forzar un cómputo real del modelo (no un hit de cache
    # de otro test) y así validar la instrumentación end-to-end.
    get_embedding("Incendio forestal reportado en Lima, RSK-007 metrics smoke test")

    output = metrics.export_prometheus().decode("utf-8")
    assert "nlp_embedding_norm_count" in output


@pytest.mark.service
@pytest.mark.slow
@pytest.mark.hf_model
def test_classifier_trainer_feeds_classifier_confidence_metric_with_real_data():
    """Tras clasificar un evento real, /metrics debe reflejar su confianza (RSK-007)."""
    from app.core.metrics import metrics
    from app.services.classifier_trainer import classify

    result = classify("robo a mano armada en el centro de Lima")
    assert result["method"] in ("trained", "zero_shot")

    output = metrics.export_prometheus().decode("utf-8")
    assert "nlp_classifier_confidence" in output
    assert f'method="{result["method"]}"' in output


@pytest.mark.route
def test_metrics_endpoint_exposes_nlp_quality_signals(client):
    """El endpoint /metrics expone las métricas de calidad NLP de RSK-007."""
    from app.core.metrics import metrics

    metrics.record_embedding_norm(3.14)
    metrics.record_classifier_confidence(0.75, method="trained")

    response = client.get("/metrics")
    body = response.text

    assert "nlp_embedding_norm" in body
    assert "nlp_classifier_confidence" in body
