# ADR-0002: OpenTelemetry (tracing) + Prometheus (métricas) como stack de observabilidad, sin collector real desplegado

**Estado:** Aceptado
**Fecha:** 2026-12-04 (Prometheus, `PW-O03`) — 2026-12-07 / 2026-12-14 (OpenTelemetry, `PW-O01`)
**Relacionado:** `PW-O01` y `PW-O03` de `docs/audit/20_PENDING_WORK.md`; secciones 8, 17, 20 y 23 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

El proyecto ya tenía un `MetricsCollector` propio en `backend/app/core/metrics.py` con contadores en memoria, pero solo expuesto vía `get_stats()` interno (uso administrativo), sin formato de scraping estándar (`PW-O03`). Por separado, `PW-O01` pedía "Integrar OpenTelemetry para distributed tracing a través del pipeline Kafka (Ingesta → NLP → Event → Risk) y requests HTTP" — el pipeline de streaming (Kafka + 3 consumers: `nlp_consumer`, `event_consumer`, `risk_consumer`) no tenía ninguna forma de correlacionar un evento a través de sus etapas salvo logs sueltos.

Ninguna de las dos rondas tuvo acceso a un entorno de staging/producción real con Docker disponible (confirmado repetidamente en las secciones citadas: "sin Docker disponible en este entorno local"), lo que limitó el alcance a lo verificable sin infraestructura externa.

## Decisión

**Métricas:** extender el `MetricsCollector` ya existente (no reescribirlo) para que alimente, además de sus contadores en memoria, un `CollectorRegistry` de `prometheus-client` (sección 8): `Counter http_requests_total`, `Histogram http_request_duration_seconds`, `Counter pipeline_items_total`, `Gauge db_pool_size/...`, expuestos en `GET /metrics` en formato de exposición de texto Prometheus, sin autenticación JWT y excluido del rate limiting genérico (porque el scraping periódico de un sistema de monitoreo no debe competir con el límite pensado para tráfico de usuario). Más tarde (sección 14, no citada en el enunciado de esta tarea pero parte del mismo stack) se añadieron métricas de calidad NLP (`nlp_embedding_norm`, `nlp_classifier_confidence`) sobre el mismo registro.

**Tracing:** SDK de OpenTelemetry (`opentelemetry-api`/`sdk` + instrumentación de FastAPI, SQLAlchemy y Redis), con un módulo propio `backend/app/core/tracing.py` (sección 17) que: usa `OTLPSpanExporter` solo si existe la variable de entorno `OTEL_EXPORTER_OTLP_ENDPOINT`, cae a `ConsoleSpanExporter` en desarrollo si no hay endpoint configurado, y no exporta nada (`TracerProvider` activo sin processor) en cualquier otro caso — para no generar ruido en logs de producción sin un collector real que los consuma. Se instrumentaron manualmente los 3 consumers del pipeline con spans por item procesado (sección 17), y luego se cerró la propagación de contexto real entre ellos usando headers W3C `traceparent`/`tracestate` sobre los headers nativos de `kafka-python` (sección 20), hasta cubrir también el primer productor (`raw_items`, sección 23) — de modo que un mismo `trace_id` de OTel es seguible desde la request HTTP de ingesta hasta el resultado del risk engine.

**Decisión explícita de NO desplegar un collector real todavía:** ninguna de las rondas tocó `docker-compose.yml` para añadir Jaeger/Tempo/un collector OTLP, ni para añadir un scrape job de Prometheus — por ser cambios de infraestructura que requieren confirmación explícita del usuario según las reglas del proyecto ("No modificar `docker-compose.yml`... sin confirmación explícita"), y porque no existe todavía un entorno de staging donde desplegarlo con sentido.

## Alternativas consideradas

- **Reescribir `MetricsCollector` desde cero con una librería distinta**, en vez de envolver el existente: descartado explícitamente — la sección 8 dice literalmente "exposición... del `MetricsCollector` ya existente, sin reescribirlo". Se prefirió extender el código real en producción sobre introducir un componente paralelo.
- **Un APM comercial o un stack distinto de tracing (Datadog, New Relic, Zipkin) en vez de OpenTelemetry** (inferencia razonable, no documentada explícitamente): no se encontró registro de que se evaluaran alternativas comerciales; OpenTelemetry es el estándar vendor-neutral de la industria y permite posponer la elección del backend de visualización (Jaeger, Tempo, un SaaS) para cuando exista staging, sin reinstrumentar código — ventaja directamente relevante dado que el proyecto no tiene collector desplegado.
- **Desplegar un collector real (Jaeger/Tempo) ya en esta ronda**: considerada y descartada explícitamente por falta de infraestructura de staging y por la regla de no tocar `docker-compose.yml` sin confirmación del usuario (señalado como pendiente explícito en las secciones 17, 20 y 23).
- **Propagar contexto de tracing como campo extra en el payload JSON de negocio de Kafka**, en vez de usar headers nativos del mensaje: descartado a favor de usar los headers W3C estándar sobre el mecanismo de headers que ya soporta `kafka-python` (sección 20), evitando acoplar el esquema de datos de negocio a una preocupación transversal de observabilidad.

## Consecuencias

**Positivas:**
- `/metrics` es consumible por cualquier Prometheus real sin cambios de código, el día que se despliegue uno.
- El código de tracing nunca bloquea ni rompe el arranque de la app ni los threads del pipeline (todo degrada a `logger.warning`/no-op si OTel falla), verificado con tests que simulan fallos (sección 17).
- Al cierre de la sección 23, la propagación de contexto está completa a nivel de código desde la request HTTP de ingesta hasta el risk engine — solo falta un backend de visualización para aprovecharlo.
- No se introdujo ningún secreto ni dependencia de red obligatoria: con `OTEL_EXPORTER_OTLP_ENDPOINT` sin definir, todo sigue funcionando localmente sin collector.

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- Sin un collector real desplegado, nadie puede hoy *ver* una traza end-to-end — el valor de la instrumentación es potencial hasta que exista staging y se despliegue Jaeger/Tempo/un OTLP collector (bloqueado por infraestructura, no por código).
- `nlp_classifier_confidence` (métrica de calidad NLP, sección 14) solo tiene cobertura real cuando se usan los endpoints manuales `/ml/classify`/`/ml/zero-shot` — el pipeline de streaming en vivo no invoca el clasificador ML, así que esa métrica específica no refleja aún el tráfico real del pipeline.
- No se añadió ningún scrape job de Prometheus a `docker-compose.yml` — si se despliega un Prometheus externo, requiere ese paso adicional, pendiente de decisión del usuario.
- `PW-O01` sigue en estado "En progreso" (no cerrado): el criterio de éxito completo exige trazas visibles de punta a punta contra un collector real, que no existe todavía.
