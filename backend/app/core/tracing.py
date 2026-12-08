"""Distributed tracing con OpenTelemetry (PW-O01, mitigación parcial).

Alcance deliberado de esta mitigación:

- Auto-instrumentación de FastAPI (requests HTTP), SQLAlchemy (queries) y
  Redis (cache) vía los paquetes oficiales `opentelemetry-instrumentation-*`.
- Spans manuales en los consumers del pipeline Kafka (`streaming/nlp_consumer.py`,
  `event_consumer.py`, `risk_consumer.py`) para que cada item procesado genere
  al menos un span por etapa, enlazado al `pipeline_trace_id` propio del
  proyecto (ver `services/ingestion_service.py`) como atributo de span.
- Propagación de contexto distribuido real entre los consumers: cada etapa
  del pipeline (`nlp_consumer` -> `event_consumer` -> `risk_consumer`) corre
  en su propio hilo (no proceso/servicio separado) y se comunican por Kafka;
  el cliente usado es `kafka-python` (`app.core.kafka_producer`,
  `app.core.kafka_consumer`), que soporta headers nativos de mensaje tanto al
  producir (`KafkaProducer.send(..., headers=[(str, bytes), ...])`) como al
  consumir (`ConsumerRecord.headers`). Se usa ese mecanismo nativo (no un
  campo adicional en el payload JSON) para inyectar/extraer el contexto W3C
  `traceparent`/`tracestate` vía `opentelemetry.propagate.inject()` /
  `.extract()` (ver `inject_trace_context_as_kafka_headers()` y
  `extract_trace_context_from_kafka_headers()` abajo). Así, el span del
  siguiente consumer se abre como hijo real del span del productor anterior
  (mismo `trace_id` de OTel), visible en cualquier backend de trazas
  compatible, además del atributo propio `pipeline.trace_id` que se conserva
  en paralelo como identificador humano-legible y como fallback si OTel no
  está configurado en algún entorno.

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
def start_span(name: str, *, parent_context=None, **attributes):
    """Context manager seguro para instrumentar manualmente el pipeline Kafka.

    Pensado para los consumers de `streaming/` (`nlp_consumer.py`,
    `event_consumer.py`, `risk_consumer.py`), que corren en threads daemon de
    larga duración: si OpenTelemetry no está instalado, no se configuró
    `setup_tracing()`, o cualquier llamada falla, se degrada a un no-op
    silencioso (loggeado en DEBUG) en vez de propagar la excepción y tumbar
    el thread del consumer.

    `parent_context`: contexto de OTel opcional (típicamente el devuelto por
    `extract_trace_context_from_kafka_headers()`) bajo el cual abrir este
    span como hijo. Si se omite (`None`, el default), se usa el contexto
    activo actual, igual que antes de soportar propagación entre consumers.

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
        if parent_context is not None:
            span_cm = tracer.start_as_current_span(name, context=parent_context)
        else:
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


def inject_trace_context_as_kafka_headers() -> list[tuple[str, bytes]] | None:
    """Inyecta el contexto de trace (span) actualmente activo como headers
    nativos de un mensaje Kafka, para que el siguiente consumer del pipeline
    pueda abrir su span como hijo real del span del productor.

    Usa el propagador global de OTel (W3C Trace Context por defecto:
    headers `traceparent` y, si aplica, `tracestate`) vía
    `opentelemetry.propagate.inject()`. Debe llamarse *dentro* del bloque
    `with start_span(...)` del productor, para que el contexto activo
    inyectado sea el de ese span (y no el de un span padre más externo o
    ninguno).

    Devuelve `None` (nunca lanza) si OTel no está instalado, no hay ningún
    span/contexto activo que inyectar, o cualquier otro fallo — en ese caso
    `produce()` simplemente envía el mensaje sin headers de tracing, igual
    que el comportamiento previo a esta función.
    """
    try:
        from opentelemetry.propagate import inject

        carrier: dict[str, str] = {}
        inject(carrier)
        if not carrier:
            return None
        return [(key, value.encode("utf-8")) for key, value in carrier.items()]
    except Exception as e:  # noqa: BLE001 - deliberado: nunca debe tumbar el producer.
        logger.debug("No se pudo inyectar contexto de tracing en headers Kafka: %s", e)
        return None


def extract_trace_context_from_kafka_headers(headers):
    """Reconstruye un contexto de OTel a partir de los headers nativos de un
    mensaje Kafka (`ConsumerRecord.headers`, lista de tuplas `(str, bytes)`),
    inyectados previamente por `inject_trace_context_as_kafka_headers()`.

    Pensado para pasarse como `parent_context=` a `start_span()` en el
    consumer siguiente, de forma que su span se abra como hijo del span del
    productor en vez de uno independiente.

    Devuelve `None` (nunca lanza) si `headers` es falsy, OTel no está
    instalado, o la extracción falla por cualquier motivo — en ese caso
    `start_span()` simplemente abre el span bajo el contexto activo actual,
    igual que el comportamiento previo a esta función.
    """
    if not headers:
        return None
    try:
        from opentelemetry.propagate import extract

        carrier: dict[str, str] = {}
        for key, value in headers:
            if isinstance(value, bytes):
                value = value.decode("utf-8")
            if value is not None:
                carrier[key] = value
        if not carrier:
            return None
        return extract(carrier)
    except Exception as e:  # noqa: BLE001 - deliberado: nunca debe tumbar el consumer.
        logger.debug("No se pudo extraer contexto de tracing de headers Kafka: %s", e)
        return None
