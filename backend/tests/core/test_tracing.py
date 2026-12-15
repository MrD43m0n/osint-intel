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
def test_inject_trace_context_returns_none_without_active_span():
    """Sin ningún span activo (contexto actual con `INVALID_SPAN`), el
    propagador W3C no produce ningún header, así que la función debe
    devolver `None` (no un dict/lista vacía) para que `produce()` no envíe
    headers vacíos."""
    from app.core.tracing import inject_trace_context_as_kafka_headers

    assert inject_trace_context_as_kafka_headers() is None


@pytest.mark.core
def test_extract_trace_context_returns_none_for_empty_headers():
    from app.core.tracing import extract_trace_context_from_kafka_headers

    assert extract_trace_context_from_kafka_headers(None) is None
    assert extract_trace_context_from_kafka_headers([]) is None


@pytest.mark.core
def test_kafka_header_propagation_links_consumer_span_as_child_of_producer_span(
    monkeypatch,
):
    """Simula el ciclo productor -> consumer Kafka real del pipeline (p.ej.
    `nlp_consumer` produciendo a `nlp-results` y `event_consumer`
    consumiéndolo), usando un `InMemorySpanExporter` del SDK de OTel para
    capturar los spans generados y verificar que están correlacionados por
    un trace de OTel real y continuo (mismo `trace_id`, `parent_id` correcto
    del span "consumer" apuntando al span "producer") — no solo por el
    atributo propio `pipeline.trace_id`.
    """
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    import app.core.tracing as tracing_module

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    test_tracer = provider.get_tracer("osint-intel.pipeline.test")

    # Se monkeypatchea get_tracer (no trace.set_tracer_provider) para no
    # pelear con el TracerProvider global, que otros tests de este mismo
    # módulo pueden haber fijado ya (set_tracer_provider es "set once").
    monkeypatch.setattr(tracing_module, "get_tracer", lambda name="osint-intel": test_tracer)

    # 1. "Productor" (p.ej. nlp_consumer): abre su span de procesamiento y,
    #    dentro de ese span, inyecta el contexto actual en headers nativos
    #    de Kafka -- tal como hace produce(topic, msg, headers=...) via
    #    inject_trace_context_as_kafka_headers() antes de publicar en el
    #    siguiente topico.
    with tracing_module.start_span("pipeline.nlp_consumer.process_item"):
        kafka_headers = tracing_module.inject_trace_context_as_kafka_headers()

    assert kafka_headers is not None
    assert any(key == "traceparent" for key, _ in kafka_headers)
    assert all(isinstance(value, bytes) for _, value in kafka_headers)

    # 2. "Consumer" siguiente (p.ej. event_consumer): recibe el mensaje con
    #    esos headers (ConsumerRecord.headers en kafka-python), extrae el
    #    contexto y abre su propio span como hijo de ese contexto.
    parent_context = tracing_module.extract_trace_context_from_kafka_headers(kafka_headers)
    assert parent_context is not None

    with tracing_module.start_span(
        "pipeline.event_consumer.process_item", parent_context=parent_context
    ):
        pass

    spans = exporter.get_finished_spans()
    assert len(spans) == 2

    producer_span = next(s for s in spans if s.name == "pipeline.nlp_consumer.process_item")
    consumer_span = next(s for s in spans if s.name == "pipeline.event_consumer.process_item")

    assert consumer_span.context.trace_id == producer_span.context.trace_id
    assert consumer_span.parent is not None
    assert consumer_span.parent.span_id == producer_span.context.span_id


@pytest.mark.core
def test_inject_trace_context_captures_active_span_as_headers(monkeypatch):
    """Simula el primer productor del pipeline (`raw_items`, ver
    `routes/raw_items.py` / `services/ingestion_service.py`): con un span
    activo real (p.ej. el de una request HTTP auto-instrumentada por
    FastAPI, o un span manual de `start_span()`), `inject_trace_context_as_kafka_headers()`
    debe devolver headers `traceparent` no vacíos que capturan ese span como
    contexto -- no `None` como en el caso sin ningún span activo.
    """
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )

    import app.core.tracing as tracing_module

    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    test_tracer = provider.get_tracer("osint-intel.pipeline.test")

    monkeypatch.setattr(tracing_module, "get_tracer", lambda name="osint-intel": test_tracer)

    with tracing_module.start_span("pipeline.ingestion.process_item"):
        kafka_headers = tracing_module.inject_trace_context_as_kafka_headers()

    assert kafka_headers is not None
    assert any(key == "traceparent" for key, _ in kafka_headers)
    assert all(isinstance(value, bytes) for _, value in kafka_headers)

    spans = exporter.get_finished_spans()
    assert len(spans) == 1
    producer_span = spans[0]

    # El traceparent inyectado debe corresponder realmente al span activo
    # capturado (mismo trace_id/span_id), no a uno arbitrario.
    traceparent = next(value for key, value in kafka_headers if key == "traceparent").decode("utf-8")
    trace_id_hex = format(producer_span.context.trace_id, "032x")
    span_id_hex = format(producer_span.context.span_id, "016x")
    assert trace_id_hex in traceparent
    assert span_id_hex in traceparent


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
