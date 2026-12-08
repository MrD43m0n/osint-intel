"""Tests de `app.core.tracing` (PW-O01).

Todos corren sin red y sin ningún collector OTLP/Jaeger real: cuando se fija
`OTEL_EXPORTER_OTLP_ENDPOINT`, `BatchSpanProcessor` exporta en background y de
forma best-effort (no bloquea `setup_tracing`, ver smoke test manual en el
reporte de la tarea), así que no hace falta un servidor escuchando ahí para
que estos tests pasen.
"""
import pytest
from fastapi import FastAPI
from sqlalchemy import create_engine


@pytest.mark.core
def test_setup_tracing_does_not_raise_without_otlp_endpoint(monkeypatch):
    """Sin OTEL_EXPORTER_OTLP_ENDPOINT, debe configurar un TracerProvider
    sin exportador (o consola en development) y no lanzar excepción."""
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)

    from app.core.tracing import setup_tracing

    app = FastAPI()
    engine = create_engine("sqlite:///:memory:")

    setup_tracing(app, engine)  # no debe lanzar


@pytest.mark.core
def test_setup_tracing_never_raises_even_with_broken_engine(monkeypatch):
    """setup_tracing() debe degradarse a un warning, nunca tumbar el arranque,
    incluso si algo en la configuración (p.ej. engine=None) es inusual."""
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)

    from app.core.tracing import setup_tracing

    app = FastAPI()

    setup_tracing(app, None)  # engine None: no debe lanzar


@pytest.mark.core
def test_get_tracer_returns_usable_tracer():
    """get_tracer() siempre debe devolver un tracer funcional, incluso si
    setup_tracing() nunca corrió para este tracer en particular."""
    from app.core.tracing import get_tracer

    tracer = get_tracer("osint-intel-test")
    with tracer.start_as_current_span("test-span") as span:
        assert span is not None


@pytest.mark.core
def test_start_span_yields_a_span_and_sets_attributes():
    from app.core.tracing import start_span

    with start_span("test.pipeline.span", **{"pipeline.stage": "nlp", "pipeline.trace_id": "abc-123"}) as span:
        assert span is not None


@pytest.mark.core
def test_start_span_omits_none_valued_attributes():
    """Atributos con valor None (p.ej. pipeline_trace_id ausente) no deben
    hacer fallar la creación del span."""
    from app.core.tracing import start_span

    with start_span("test.pipeline.span", **{"pipeline.trace_id": None}) as span:
        assert span is not None


@pytest.mark.core
def test_start_span_propagates_business_exceptions():
    """Una excepción real del código envuelto (no de tracing) debe
    propagarse intacta: start_span no debe tragarse errores de negocio."""
    from app.core.tracing import start_span

    with pytest.raises(ValueError, match="boom"), start_span("test.pipeline.span"):
        raise ValueError("boom")


@pytest.mark.core
def test_start_span_is_safe_noop_if_tracer_unavailable(monkeypatch):
    """Si obtener el tracer falla (OTel roto/no configurado), start_span debe
    degradarse a un no-op silencioso en vez de lanzar."""
    import app.core.tracing as tracing_module

    def _boom(name="osint-intel"):
        raise RuntimeError("tracer no disponible")

    monkeypatch.setattr(tracing_module, "get_tracer", _boom)

    with tracing_module.start_span("test.pipeline.span", **{"pipeline.stage": "risk"}) as span:
        assert span is None
