# Plan de Observabilidad — OSINT Intel

## 1. Resumen ejecutivo

Este documento define el estado actual de observabilidad del proyecto OSINT Intel, las carencias detectadas y un plan de evolución hacia una observabilidad completa y distribuida. OSINT Intel implementa dos de los tres pilares fundamentales de observabilidad (logs y métricas), pero carece de tracing distribuido, dashboards operacionales y alertas automatizadas.

**Objetivo:** Evaluar la cobertura actual y proponer un camino incremental hacia observabilidad completa, alineado con las fases de madurez del proyecto (piloto → producción → estado).

## 2. Estado actual

### 2.1 Pilares de observabilidad

| Pilar | Estado | Componente | Cobertura |
|---|---|---|---|
| **Logs** | Implementado | `JSONFormatter`, `PlainFormatter`, `RequestIDFilter` | Backend completo |
| **Métricas** | Implementado | `MetricsCollector` | Request count, latency, p95, pipeline stages |
| **Tracing** | No implementado | — | Sin tracing distribuido |

### 2.2 Componentes de logging

#### Formateadores

| Formatter | Entorno | Formato | Uso |
|---|---|---|---|
| `JSONFormatter` | Producción | JSON estructurado | Un solo evento por línea, parseable por ELK/Loki/Datadog |
| `PlainFormatter` | Desarrollo | Texto plano legible | Depuración manual en terminal |

#### Filtros y campos

| Campo / Filtro | Descripción | Obligatorio |
|---|---|---|
| `correlation_id` | UUID único por request, propagado en toda la cadena | Sí |
| `RequestIDFilter` | Inyecta `correlation_id` en cada log emitido | Sí |
| `timestamp` | ISO 8601 con timezone UTC | Sí |
| `level` | Nivel del log (DEBUG, INFO, WARNING, ERROR, CRITICAL) | Sí |
| `module` | Módulo Python que emitió el log | Sí |

#### Ejemplo de log estructurado (producción)

```json
{
  "timestamp": "2026-07-19T14:32:01.234Z",
  "level": "INFO",
  "module": "app.services.risk_engine",
  "correlation_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "message": "Risk assessment completed",
  "event_id": 1234,
  "risk_score": 0.82,
  "duration_ms": 45
}
```

### 2.3 Sistema de métricas: MetricsCollector

El componente `MetricsCollector` implementa métricas in-process con thread-safety.

#### Métricas HTTP

| Métrica | Tipo | Descripción |
|---|---|---|
| `request_count` | Counter | Número total de requests por endpoint y método HTTP |
| `request_latency` | Histogram | Latencia de cada request (segundos) |
| `request_p95` | Gauge | Percentil 95 de latencia (ventana deslizante) |

#### Métricas de pipeline (streaming)

| Métrica | Tipo | Descripción |
|---|---|---|
| `pipeline_success_per_stage` | Counter | Exitosas por etapa: nlp → event → risk → anomaly |
| `pipeline_error_per_stage` | Counter | Errores por etapa |
| `pipeline_latency_per_stage` | Histogram | Latencia por etapa |

#### Endpoint admin de métricas

| Endpoint | Función |
|---|---|
| `GET /admin/stats` | Resumen general: requests totales, uptime, versión |
| `GET /admin/pipeline-status` | Estado del pipeline streaming: consumidores activos, lag |
| `GET /admin/audit/recent` | Últimos eventos de auditoría |

### 2.4 Health checks

| Endpoint | Componentes verificados | Modo |
|---|---|---|
| `GET /health/live` | Proceso vivo | Liveness probe (Kubernetes) |
| `GET /health/ready` | DB + Redis + Kafka + connection pool | Readiness probe (Kubernetes) |
| `GET /health` | Todos los anteriores | Health check general |

## 3. Carencias detectadas

### 3.1 Tracing distribuido

**Problema:** No existe tracing distribuido. En un sistema con Kafka consumers, múltiples servicios y bases de datos, no es posible rastrear una solicitud a través de todos los componentes.

| Componente actual | Limitación |
|---|---|
| `correlation_id` | Solo propagado en requests HTTP, no en Kafka messages ni en calls internos |
| Logs estructurados | Permiten correlación por `correlation_id`, pero no dan visibilidad de latencia por span |
| `MetricsCollector` | Métricas agregadas, sin desglose por trace individual |

### 3.2 Dashboards y visualización

**Problema:** No existen dashboards operacionales. Las métricas de `MetricsCollector` solo están accesibles vía endpoints admin (texto JSON), sin visualización gráfica.

| Necesidad | Estado |
|---|---|
| Dashboard de salud del sistema | No implementado |
| Dashboard de pipeline streaming | No implementado |
| Dashboard de rendimiento HTTP | No implementado |
| Dashboard de base de datos | No implementado |
| Dashboard de Kafka (consumer lag) | No implementado |

### 3.3 Alertas automatizadas

**Problema:** No hay sistema de alertas. Los problemas solo se detectan cuando un usuario reporta un error o cuando se revisan manualmente los logs.

| Escenario de alerta | Estado actual |
|---|---|
| Error rate > 5% en últimos 5 min | No alerta |
| Latencia p95 > 2s | No alerta |
| Consumer lag > 1000 mensajes | No alerta |
| Disco < 10% libre | No alerta |
| DB connection pool agotado | No alerta |
| Redis unreachable | No alerta (detectado en health check, pero sin alerta externa) |

### 3.4 Logs centralizados

**Problema:** Los logs se escriben a archivos o stdout pero no se centralizan. En producción con múltiples réplicas o contenedores, consolidar logs manualmente es inviable.

| Necesidad | Estado |
|---|---|
| Agregación de logs | No implementado |
| Búsqueda por correlación_id | Solo manual (grep) |
| Retención de logs | Depende del motor del contenedor |
| Alertas por patrón de logs | No implementado |

## 4. Recomendaciones

### 4.1 Tracing distribuido: OpenTelemetry

**Justificación:** OpenTelemetry es el estándar open-source para tracing, metrics y logs. Integra nativamente con FastAPI, SQLAlchemy, Redis, Kafka y PostgreSQL.

#### Implementación propuesta

```python
# Integración en app/main.py
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.kafka import KafkaInstrumentor

# Configurar provider
provider = TracerProvider()
processor = BatchSpanProcessor(OTLPSpanExporter(endpoint="http://otel-collector:4317"))
provider.add_span_processor(processor)
trace.set_tracer_provider(provider)

# Instrumentar componentes
FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine)
RedisInstrumentor().instrument()
KafkaInstrumentor().instrument()
```

#### Propagación de contexto en Kafka

```python
# Producer: inyectar contexto en headers del mensaje
from opentelemetry.propagate import inject

def produce_with_trace(message):
    headers = {}
    inject(headers)
    producer.send(topic, value=message, headers=headers)

# Consumer: extraer contexto de headers
from opentelemetry.propagate import extract

def consume_with_trace(message):
    ctx = extract(message.headers)
    with trace.get_tracer(__name__).start_as_current_span("process_message", context=ctx):
        process(message.value)
```

### 4.2 Métricas exportadas: Prometheus

**Justificación:** El endpoint `/metrics` de Prometheus es el estándar para métricas time-series. Grafana consume nativamente de Prometheus.

#### Implementación propuesta

```python
# Integración con prometheus-fastapi-instrumentator
from prometheus_fastapi_instrumentator import Instrumentator

instrumentator = Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    excluded_handlers=["/health.*", "/metrics"]
)
instrumentator.instrument(app)
instrumentator.expose(app, endpoint="/metrics", include_in_schema=True)
```

#### Métricas personalizadas del pipeline

```python
from prometheus_client import Counter, Histogram, Gauge

# Pipeline metrics
PIPELINE_SUCCESS = Counter(
    "osint_pipeline_success_total",
    "Pipeline messages processed successfully",
    ["stage"]
)
PIPELINE_ERRORS = Counter(
    "osint_pipeline_errors_total",
    "Pipeline messages that failed processing",
    ["stage"]
)
PIPELINE_LATENCY = Histogram(
    "osint_pipeline_latency_seconds",
    "Pipeline processing latency per stage",
    ["stage"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
)
CONSUMER_LAG = Gauge(
    "osint_kafka_consumer_lag",
    "Kafka consumer lag per topic",
    ["consumer", "topic"]
)
```

### 4.3 Dashboards: Grafana

**Justificación:** Grafana es el estándar open-source para visualización de métricas. Se integra con Prometheus, Loki (logs) y Tempo (traces).

#### Dashboards propuestos

| Dashboard | Componentes | Métricas clave |
|---|---|---|
| **General Overview** | Todos los servicios | Uptime, error rate, request rate, p95 latency |
| **API Performance** | FastAPI backend | Requests/s, latency by endpoint, 4xx/5xx rate |
| **Pipeline Streaming** | Kafka consumers | Messages/s, consumer lag, processing latency by stage |
| **Database** | PostgreSQL 15 | Connection pool, query latency, active connections |
| **Cache** | Redis 7 | Hit rate, memory usage, connected clients |
| **Infrastructure** | Docker containers | CPU, memory, disk, network |

### 4.4 Alertas: Prometheus + Alertmanager

#### Reglas de alerta propuestas

```yaml
# prometheus/alert_rules.yml
groups:
  - name: osint_intel_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(osint_requests_errors_total[5m]) / rate(osint_requests_total[5m]) > 0.05
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Tasa de errores > 5% en últimos 5 minutos"

      - alert: HighLatency
        expr: histogram_quantile(0.95, rate(osint_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Latencia p95 > 2 segundos"

      - alert: KafkaConsumerLag
        expr: osint_kafka_consumer_lag > 1000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Consumer lag > 1000 mensajes"

      - alert: DatabasePoolExhausted
        expr: osint_db_pool_active / osint_db_pool_size > 0.9
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Connection pool > 90% utilized"

      - alert: RedisDown
        expr: up{job="redis"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Redis unreachable"

      - alert: DiskSpaceLow
        expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) < 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Disco < 10% libre"
```

### 4.5 Logs centralizados: Loki

**Justificación:** Loki es complemento natural de Grafana para logs. Indexa solo labels (no contenido completo), siendo más eficiente que Elasticsearch para la mayoría de casos.

#### Implementación propuesta

```yaml
# docker-compose.yml (adición)
loki:
  image: grafana/loki:2.9.0
  ports:
    - "3100:3100"
  volumes:
    - ./config/loki.yml:/etc/loki/local-config.yaml

promtail:
  image: grafana/promtail:2.9.0
  volumes:
    - /var/log:/var/log
    - ./config/promtail.yml:/etc/promtail/config.yml
```

## 5. Plan de evolución por fase

### Fase Piloto (actual)

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Logs JSON estructurados | Implementado | Ninguna |
| `correlation_id` | Implementado | Ninguna |
| `MetricsCollector` | Implementado | Ninguna |
| Health checks | Implementados | Ninguna |
| Admin endpoints | Implementados | Ninguna |
| **Total piloto** | **Suficiente** | Operación manual, sin automatización |

### Fase Producción

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Prometheus metrics endpoint | Pendiente | Instalar `prometheus-fastapi-instrumentator` + métricas custom |
| Grafana dashboards | Pendiente | Crear dashboards base: General, API, Pipeline |
| Alertas básicas | Pendiente | Configurar Alertmanager con reglas críticas |
| Loki + Promtail | Pendiente | Agregar servicios a Docker Compose |
| Tracing distribuido | Diferible | Evaluar overhead de OpenTelemetry |

### Fase Estado (Madurez completa)

| Aspecto | Estado | Acción requerida |
|---|---|---|
| OpenTelemetry tracing | Pendiente | Instrumentación completa con propagación Kafka |
| Tempo (traces) | Pendiente | Integrar con Grafana para correlación logs-traces |
| SLOs y SLIs | Pendiente | Definir objetivos de nivel de servicio |
| Runbooks automatizados | Pendiente | Respuesta automatizada a alertas comunes |
| Chaos engineering | Pendiente | Validar resiliencia del sistema |

## 6. Stack tecnológico propuesto

```
┌──────────────────────────────────────────────────────────────┐
│                    OBSERVABILITY STACK                        │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────┐   ┌───────────┐   ┌─────────┐   ┌──────────┐  │
│  │ Grafana  │◄──│ Prometheus│   │  Loki   │◄──│ Promtail │  │
│  │Dashboard │   │  Metrics  │   │  Logs   │   │Log Agent │  │
│  └────┬─────┘   └─────┬─────┘   └────┬────┘   └──────────┘  │
│       │               │              │                       │
│       │    ┌──────────┴──────┐       │                       │
│       └───►│  Alertmanager   │       │                       │
│            └────────┬────────┘       │                       │
│                     │                │                       │
│  ┌──────────────────┴────────────────┴────────────────────┐  │
│  │              OSINT Intel Backend                       │  │
│  │  ┌─────────────┐  ┌──────────────┐  ┌──────────────┐  │  │
│  │  │OTel Tracer  │  │  /metrics    │  │ Structured   │  │  │
│  │  │(spans)      │  │  (Prometheus)│  │ Logs (JSON)  │  │  │
│  │  └─────────────┘  └──────────────┘  └──────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐  │
│  │              Kafka + Consumers                         │  │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │  │
│  │  │   nlp    │ │  event   │ │   risk   │ │ anomaly  │  │  │
│  │  │ consumer │ │ consumer │ │ consumer │ │ consumer │  │  │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## 7. Estimación de esfuerzo

| Componente | Fase | Esfuerzo estimado | Dependencias |
|---|---|---|---|
| Prometheus + `/metrics` | Producción | 2-3 días | Ninguna |
| Grafana + dashboards base | Producción | 3-5 días | Prometheus |
| Alertmanager + reglas críticas | Producción | 2-3 días | Prometheus |
| Loki + Promtail | Producción | 2-3 días | Ninguna |
| OpenTelemetry tracing | Estado | 5-8 días | Collector OTel |
| Tempo (traces backend) | Estado | 3-5 días | OpenTelemetry |
| SLOs y SLIs | Estado | 3-5 días | Métricas estables |
| Runbooks automatizados | Estado | 5-10 días | Alertas configuradas |

**Total estimado:** 25-42 días de desarrollo para observabilidad completa.

## 8. Prioridades

1. **Crítico:** Prometheus + métricas exportadas (visibilidad mínima)
2. **Alto:** Grafana dashboards (operaciones diarias)
3. **Alto:** Alertas básicas (detección proactiva)
4. **Medio:** Loki + Promtail (correlación logs)
5. **Medio:** OpenTelemetry tracing (debugging distribuido)
6. **Bajo:** Tempo, SLOs, runbooks (madurez avanzada)
