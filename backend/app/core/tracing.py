"""Distributed tracing con OpenTelemetry (PW-O01, mitigación parcial).

Alcance deliberado de esta mitigación:

- Auto-instrumentación de FastAPI (requests HTTP), SQLAlchemy (queries) y
  Redis (cache) vía los paquetes oficiales `opentelemetry-instrumentation-*`.
- Spans manuales en los consumers del pipeline Kafka (`streaming/nlp_consumer.py`,
  `event_consumer.py`, `risk_consumer.py`) para que cada item procesado genere
  al menos un span por etapa, enlazado al `pipeline_trace_id` propio del
  proyecto (ver `services/ingestion_service.py`) como atributo de span.
- NO hay propagación de contexto distribuido real entre los consumers: cada
  uno corre en su propio hilo (no proceso/servicio separado) y se comunican
  por Kafka con payloads planos, así que el span de NLP y el de Risk para el
  "mismo" item NO son hijos de un único trace de OTel — son spans
  independientes que comparten el atributo `pipeline.trace_id` para poder
  correlacionarlos manualmente (p.ej. filtrando por ese atributo en el
  backend de trazas). Implementar context propagation real (inyectar/extraer
  traceparent en el mensaje de Kafka) es trabajo adicional fuera de este
  alcance; este módulo deja la base lista para hacerlo después sin romper
  nada (ver nota de avance en docs/audit/20_PENDING_WORK.md, PW-O01).

Exportación de spans, sin desplegar ningún collector:

- Si la variable de entorno `OTEL_EXPORTER_OTLP_ENDPOINT` está definida, se
  exportan los spans vía OTLP/HTTP a ese endpoint (Jaeger, un collector
  genérico, etc.) usando un `BatchSpanProcessor`.
- Si NO está definida y el entorno (`settings.ENV`) es "development", se
  imprimen los spans por stdout con `ConsoleSpanExporter`, para poder
  inspeccionar trazas localmente sin levantar infraestructura.
- Si NO está definida en cualquier otro entorno (testing/production sin
  configurar todavía el collector), no se agrega ningún `SpanProcessor`: el
  `TracerProvider` queda activo y los spans se crean/cierran con normalidad
  (el código instrumentado nunca falla ni cambia de comportamiento), pero no
  se exportan a ningún lado. Se decide así, en vez de usar siempre
  `ConsoleSpanExporter`, para no ensuciar los logs de producción (que ya son
  JSON estructurado, ver `core/logging_config.py`) con spans que nadie va a
  leer mientras no exista un collector real configurado.

Nada de esto requiere red ni un collector corriendo: sin
`OTEL_EXPORTER_OTLP_ENDPOINT` no se intenta ninguna conexión saliente.
"""
import logging
import os
import sys
from contextlib import contextmanager

logger = logging.getLogger(__name__)

_tracing_configured = False


def is_tracing_configured() -> bool:
    return _tracing_configured


def setup_tracing(app, engine) -> None:
    """Configura el `TracerProvider` global e instrumenta FastAPI/SQLAlchemy/Redis.

    Nunca lanza: cualquier fallo (paquete no instalado, instrumentación ya
    aplicada, error de configuración del exporter) se degrada a un warning en
    el log, para no tumbar el arranque de la aplicación — ver el try/except
    adicional alrededor de esta llamada en `app.main.lifespan`.
    """
    global _tracing_configured
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import (
            BatchSpanProcessor,
            ConsoleSpanExporter,
        )

        from app.core.config import settings

        resource = Resource.create({"service.name": "osint-intel-backend"})
        provider = TracerProvider(resource=resource)

        otlp_endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
        if otlp_endpoint:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter,
            )

            provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
            logger.info(
                "OpenTelemetry tracing: exportando spans via OTLP a %s", otlp_endpoint
            )
        elif settings.ENV == "development":
            provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
            logger.info(
                "OpenTelemetry tracing: exportando spans a consola "
                "(modo development, OTEL_EXPORTER_OTLP_ENDPOINT no configurado)"
            )
        else:
            logger.info(
                "OpenTelemetry tracing: TracerProvider activo sin exportador "
                "(OTEL_EXPORTER_OTLP_ENDPOINT no configurado); los spans se "
                "crean pero no se exportan a ningun destino"
            )

        trace.set_tracer_provider(provider)

        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)

        if engine is not None:
            from opentelemetry.instrumentation.sqlalchemy import (
                SQLAlchemyInstrumentor,
            )

            SQLAlchemyInstrumentor().instrument(engine=engine)

        from opentelemetry.instrumentation.redis import RedisInstrumentor

        RedisInstrumentor().instrument()

        _tracing_configured = True
        logger.info(
            "OpenTelemetry tracing configurado (FastAPI + SQLAlchemy + Redis)"
        )
    except Exception as e:  # noqa: BLE001 - deliberado: nunca debe tumbar el arranque de la app.
        logger.warning(
            "OpenTelemetry tracing no se pudo configurar; continuando sin "
            "tracing (esto no afecta el funcionamiento de la aplicación): %s",
            e,
        )


def get_tracer(name: str = "osint-intel"):
    """Tracer usable incluso si `setup_tracing()` nunca corrió o falló.

    `opentelemetry.trace.get_tracer()` devuelve, por defecto, un tracer sobre
    un `NoOpTracerProvider` si nunca se llamó `set_tracer_provider(...)`, así
    que esta función nunca lanza y los `start_as_current_span(...)` en los
    consumers del pipeline son no-ops baratos en ese caso (p.ej. en tests que
    no invocan `setup_tracing`, o si el paquete no está instalado en algún
    entorno — ver el import diferido abajo).
    """
    from opentelemetry import trace

    return trace.get_tracer(name)


@contextmanager
def start_span(name: str, **attributes):
    """Context manager seguro para instrumentar manualmente el pipeline Kafka.

    Pensado para los consumers de `streaming/` (`nlp_consumer.py`,
    `event_consumer.py`, `risk_consumer.py`), que corren en threads daemon de
    larga duración: si OpenTelemetry no está instalado, no se configuró
    `setup_tracing()`, o cualquier llamada falla, se degrada a un no-op
    silencioso (loggeado en DEBUG) en vez de propagar la excepción y tumbar
    el thread del consumer.

    Los `attributes` con valor `None` se omiten (p.ej. `pipeline_trace_id`
    ausente en un mensaje).

    Importante: solo la parte de *crear* el span se protege con un
    try/except amplio (para degradar a no-op si OTel falla). El `yield` que
    envuelve el código del caller NO atrapa excepciones de negocio — si el
    procesamiento del item falla, esa excepción se registra en el span (si
    existe) y se re-lanza intacta, tal como la maneja hoy el `try/except`
    propio de cada consumer.
    """
    span_cm = None
    span = None
    try:
        tracer = get_tracer("osint-intel.pipeline")
        span_cm = tracer.start_as_current_span(name)
        span = span_cm.__enter__()
        for key, value in attributes.items():
            if value is not None:
                span.set_attribute(key, value)
    except Exception as e:  # noqa: BLE001 - deliberado: nunca debe tumbar el consumer.
        logger.debug("Tracing span '%s' omitido/fallido al iniciar: %s", name, e)
        span_cm = None
        span = None

    try:
        yield span
    except BaseException:
        if span_cm is not None:
            try:
                span_cm.__exit__(*sys.exc_info())
            except Exception:  # noqa: BLE001, S110 - cierre de span best-effort, no debe ocultar la excepción real que se re-lanza abajo.
                pass
        raise
    else:
        if span_cm is not None:
            try:
                span_cm.__exit__(None, None, None)
            except Exception:  # noqa: BLE001, S110 - cierre de span best-effort, no es un error de negocio.
                pass
