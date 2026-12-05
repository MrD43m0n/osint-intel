# 20. Trabajo Pendiente

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha** | Julio 2026 |
| **Estado** | Piloto avanzado / Preproducción |
| **Total ítems pendientes** | 17 |

---

## 1. Resumen por Categoría

| Categoría | Ítems | Prioridad promedio |
|-----------|-------|-------------------|
| Testing | 3 | P1 |
| Observabilidad | 3 | P2 |
| Seguridad | 4 | P1–P2 |
| Infraestructura | 4 | P1–P2 |
| Documentación | 3 | P2–P3 |

---

## 2. Testing

### PW-T01: Tests de Frontend (Vitest/Jest)

| Campo | Valor |
|-------|-------|
| **ID** | PW-T01 |
| **Categoría** | Testing |
| **Prioridad** | P1 |
| **Estado** | En progreso |
| **Esfuerzo estimado** | 2–4 semanas |
| **Dependencias** | Ninguna |
| **Descripción** | Configurar framework de testing (Vitest recomendado) y crear tests para componentes críticos del frontend React 19 (85 archivos TS/TSX). |
| **Alcance mínimo** | Setup Vitest + RTL, tests de stores (Zustand), tests de servicios API, tests de componentes críticos (Dashboard, Login, COP), integración en CI |
| **Criterio de éxito** | Cobertura mínima 40% en componentes críticos, ejecución automática en CI |
| **Riesgo si no se hace** | Regresiones visuales o funcionales llegan a producción sin detección |
| **Nota de avance** | Framework instalado y funcionando (Vitest + React Testing Library + jsdom, `frontend/vitest.config.ts`, `frontend/src/test/setup.ts`). Ronda 2: se agregaron tests de `CopPage` (la página que cumple el rol de "Dashboard" principal — es la ruta raíz `/cop` del COP, mockeando sus paneles hijos y los stores `useCopStore`/`useWebSocketStore` para verificar que al montar llama a `fetchAll()` y `connect()`, y al desmontar llama a `disconnect()`), de dos componentes más de `components/cop/` (`CopKpiBar` y `DecisionLogPanel`, mockeando `useCopStore`/`c2Service` respectivamente) y de dos servicios más (`risk.service` y `tasks.service`, mockeando `api` igual que `resources.service.test.ts`). Total ahora: **9 archivos de test, 47 tests pasando** (`npm run test`). Se instaló `@vitest/coverage-v8` y se agregó el script `test:coverage`; `npm run test:coverage` da **40.61% statements / 44.78% branches / 40.29% funcs / 41.08% lines**, pero ese número es sobre el subconjunto de archivos que los tests tocan (el reporter v8 por defecto no instrumenta archivos que ningún test importa), no sobre el frontend completo. Varios componentes/servicios críticos de COP siguen en 0% porque ningún test los importa todavía: `CopMap.tsx` (mapa Leaflet real — mockeado, no probado directamente), `LayerControlPanel`, `ResourcesPanel`, `LiveAlertToast`, `CriticalAssetManager`, `CorrelationPanel`, `SitrepGenerator`, `RecommendationsPanel`, `LayerAdminPanel`, `GeofenceLayer`/`HeatmapLayer`/`RouteImpactLayer`/`CriticalAssetsLayer`/`LayerRenderer`, y los servicios `sitrep.service`, `datacrim.service`, `files.service`, `layerData.service`; además `c2.service` (28%), `useCopStore`/`useRiskStore`/`useResourceStore` (12–25%) y `api.ts` (27%) solo están parcialmente cubiertos vía los tests existentes. **Falta para cerrar**: tests directos de esos servicios/componentes pendientes y de los stores `useCopStore`/`useRiskStore`/`useResourceStore`/`useSitrepStore`, hasta que el 40% se sostenga también si se mide `coverage.all: true` (todo `src/`, no solo los archivos importados por tests). `npm run test`, `npm run lint` (errores preexistentes no relacionados, ver `19_CHANGES_APPLIED.md`) y `npx tsc -b` corridos y verificados en esta ronda. |

---

### PW-T02: Tests E2E (Playwright)

| Campo | Valor |
|-------|-------|
| **ID** | PW-T02 |
| **Categoría** | Testing |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–3 semanas |
| **Dependencias** | PW-T01 (testing framework base) |
| **Descripción** | Configurar Playwright para tests end-to-end que validen flujos completos de usuario: login, visualización de dashboard, ingesta de datos, visualización de eventos. |
| **Alcance mínimo** | Flujos críticos: auth → dashboard → eventos → alertas. Mock de servicios externos (CNAT, noticias). |
| **Criterio de éxito** | Tests E2E ejecutándose en CI con < 5% flakiness |
| **Riesgo si no se hace** | Flujos completos de usuario no validados antes de producción |

---

### PW-T03: Tests de Carga (Locust)

| Campo | Valor |
|-------|-------|
| **ID** | PW-T03 |
| **Categoría** | Testing |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-T01 |
| **Descripción** | Configurar Locust para tests de carga que identifiquen cuellos de botella, punto de saturación, y comportamiento bajo estrés. |
| **Alcance mínimo** | Escenarios: 10/50/100 usuarios concurrentes, endpoints críticos (/events, /dashboard, /raw-items/ingest), métricas de latencia y throughput |
| **Criterio de éxito** | Documento de resultados con: throughput máximo, latency p95 bajo carga, punto de saturación |
| **Riesgo si no se hace** | Desconocimiento de capacidad real del sistema, posibles sorpresas en producción |

---

## 3. Observabilidad

### PW-O01: OpenTelemetry Integration

| Campo | Valor |
|-------|-------|
| **ID** | PW-O01 |
| **Categoría** | Observabilidad |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | Ninguna |
| **Descripción** | Integrar OpenTelemetry para distributed tracing a través del pipeline Kafka (Ingesta → NLP → Event → Risk) y requests HTTP. |
| **Alcance mínimo** | Auto-instrumentation de FastAPI, SQLAlchemy, Redis, Kafka. Exportación a Jaeger o collector OTLP. |
| **Criterio de éxito** | Traces completas visibles desde request HTTP hasta resultado de risk engine |
| **Riesgo si no se hace** | Difícil diagnosticar latencia y fallos en pipeline multi-step |

---

### PW-O02: Grafana Dashboards

| Campo | Valor |
|-------|-------|
| **ID** | PW-O02 |
| **Categoría** | Observabilidad |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-O03 (Prometheus endpoint) |
| **Descripción** | Desplegar Grafana con dashboards para monitoreo operacional: pipeline health, API latency, error rates, DB connection pool, Kafka consumer lag, Redis metrics. |
| **Alcance mínimo** | Dashboard de infraestructura + dashboard de pipeline + dashboard de API. Alertas para errores críticos. |
| **Criterio de éxito** | Dashboards accesibles, actualizados en tiempo real, alertas configuradas para: error rate > 5%, latency p95 > 2s |
| **Riesgo si no se hace** | Sin visualización de métricas, incidentes no detectados proactivamente |

---

### PW-O03: Prometheus Metrics Endpoint

| Campo | Valor |
|-------|-------|
| **ID** | PW-O03 |
| **Categoría** | Observabilidad |
| **Prioridad** | P2 |
| **Estado** | Cerrado |
| **Esfuerzo estimado** | 2–3 días |
| **Dependencias** | Ninguna |
| **Descripción** | Exponer métricas del MetricsCollector existente en formato Prometheus (formato text exposition) en endpoint `/metrics`. |
| **Alcance mínimo** | Endpoints de métricas: request count, latency histogram, pipeline counters, DB pool stats. Formato estándar Prometheus. |
| **Criterio de succès** | `curl /metrics` retorna métricas en formato Prometheus, scraping por Prometheus funcional |
| **Riesgo si no se hace** | Métricas colectadas pero no exportadas, sin integración con ecosistema de monitoreo |
| **Nota de cierre** | Implementado con `prometheus-client`: `backend/app/core/metrics.py` ahora alimenta, además de sus contadores en memoria ya existentes, un `CollectorRegistry` dedicado (`http_requests_total`, `http_request_duration_seconds`, `pipeline_items_total`, `db_pool_size/checked_in/checked_out/overflow`). Nuevo endpoint `GET /metrics` en `backend/app/routes/metrics.py` (sin auth JWT, excluido del rate limiting en `backend/app/core/rate_limiter.py`). Verificado con `pytest -k metrics` (4 passed) en `backend/tests/test_metrics.py`. PW-O02 (Grafana) queda desbloqueado. |

---

## 4. Seguridad

### PW-S01: Auditoría de Seguridad Formal (Pentest)

| Campo | Valor |
|-------|-------|
| **ID** | PW-S01 |
| **Categoría** | Seguridad |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–4 semanas (booking + ejecución + corrección) |
| **Dependencias** | Ninguna (puede iniciarse inmediatamente) |
| **Descripción** | Contratar auditoría de seguridad por tercero independiente: penetration testing, code review, análisis de configuración, testing de autenticación y autorización. |
| **Alcance mínimo** | Pentest de API (OWASP Top 10), testing de autenticación JWT, testing de autorización por roles, análisis de dependencias, review de configuración |
| **Criterio de éxito** | Reporte sin hallazgos CRITICAL/HIGH abiertos, todos los MEDIUM mitigados o documentados |
| **Riesgo si no se hace** | Vulnerabilidades ocultas explotables, sin validación externa de postura de seguridad |

---

### PW-S02: Revisión de Compliance (Ley 29733)

| Campo | Valor |
|-------|-------|
| **ID** | PW-S02 |
| **Categoría** | Seguridad / Legal |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–3 meses (revisión + implementación) |
| **Dependencias** | Asesor legal |
| **Descripción** | Revisar cumplimiento de la Ley 29733 de Protección de Datos Personales del Perú. Implementar controles requeridos: consentimiento, acceso, rectificación, eliminación, retención. |
| **Alcance mínimo** | Privacy Impact Assessment, política de privacidad, mecanismos de consentimiento, right to erasure, política de retención de datos, declaración de conformidad |
| **Criterio de éxito** | Declaración de conformidad con Ley 29733, todos los controles implementados y documentados |
| **Riesgo si no se hace** | Sanciones legales, daño reputacional, responsabilidad institucional |

---

### PW-S03: Gestión de Secretos (Vault)

| Campo | Valor |
|-------|-------|
| **ID** | PW-S03 |
| **Categoría** | Seguridad |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | Ninguna |
| **Descripción** | Implementar gestión profesional de secretos con HashiCorp Vault (o servicio cloud equivalente). Migrar JWT_SECRET, DATABASE_URL, ADMIN_PASSWORD y credenciales externas. |
| **Alcance mínimo** | Vault desplegado, secretos migrados, rotación automática configurada, auditoría de acceso a secretos habilitada |
| **Criterio de éxito** | Sin secretos en archivos .env en producción, rotación automática activa, audit log de accesos a secretos |
| **Riesgo si no se hace** | Secretos expuestos en disco, sin rotación, sin auditoría de acceso |
| **Nota de verificación (2026-12-04)** | Confirmado que sigue abierto: no hay Vault ni gestor de secretos equivalente en el código. `docker-compose.yml:75-76` carga secretos vía `env_file: ./backend/.env` (texto plano en disco); `docker-compose.yml:78` define `DATABASE_URL` con fallback literal `osint:osint` si `DB_USER`/`DB_PASSWORD` no están en el `.env` de la raíz. `backend/app/core/config.py` (clase `Settings`, línea 62-64) lee `JWT_SECRET`, `ADMIN_PASSWORD`, `DATABASE_URL`, `NEWSAPI_API_KEY`, `GNEWS_API_KEY` directo de `.env` vía pydantic-settings, sin capa de secret manager. `backend/.env.example` solo documenta placeholders (no son el hallazgo). No se encontró rotación automática de ningún secreto. |

---

### PW-S04: Penetration Testing

| Campo | Valor |
|-------|-------|
| **ID** | PW-S04 |
| **Categoría** | Seguridad |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-S01 (formal audit define scope) |
| **Descripción** | Ejecutar penetration testing enfocado en: autenticación JWT, autorización por roles, rate limiting bypass, inyección SQL/NOSQL, XSS, CSRF, SSRF. |
| **Alcance mínimo** | Testing manual de endpoints sensibles, fuzzing de inputs, testing de bypass de autenticación, testing de escalamiento de privilegios |
| **Criterio de éxito** | Documento de hallazgos con todos los CRITICAL/HIGH remediados |
| **Riesgo si no se hace** | Vulnerabilidades de explotación manual no cubiertas por análisis estático |

---

## 5. Infraestructura

### PW-I01: HA Deployment (Multi-node + Load Balancer)

| Campo | Valor |
|-------|-------|
| **ID** | PW-I01 |
| **Categoría** | Infraestructura |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–4 semanas |
| **Dependencias** | Ninguna (infraestructura base) |
| **Descripción** | Implementar despliegue multi-node con load balancer nginx, PostgreSQL streaming replication, Redis Sentinel, y Kafka multi-broker (3 brokers). |
| **Alcance mínimo** | 2 nodos backend, load balancer nginx, PostgreSQL primary+replica, Redis Sentinel, Kafka 3 brokers |
| **Criterio de éxito** | Fallo de un nodo no interrumpe el servicio, failover automático probado |
| **Riesgo si no se hace** | Single point of failure en cada componente, plataforma fuera de servicio ante cualquier fallo |

---

### PW-I02: DR Site y Testing

| Campo | Valor |
|-------|-------|
| **ID** | PW-I02 |
| **Categoría** | Infraestructura |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–3 semanas |
| **Dependencias** | PW-I01 |
| **Descripción** | Implementar sitio de disaster recovery con restore completo, documentar RTO/RPO, ejecutar exercise formal de DR. |
| **Alcance mínimo** | DR site configurado, backup off-site automatizado, RTO < 4h y RPO < 1h definidos, exercise documentado, runbook de recuperación |
| **Criterio de éxito** | Exercise de DR ejecutado con éxito, RTO/RPO medidos y dentro de objetivos |
| **Riesgo si no se hace** | Datos irrecuperables ante desastre real, RTO desconocido |

---

### PW-I03: CD Pipeline

| Campo | Valor |
|-------|-------|
| **ID** | PW-I03 |
| **Categoría** | DevOps |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-T01 (tests en CI) |
| **Descripción** | Implementar pipeline de continuous deployment: deploy automático a staging, deploy a producción con approval manual, rollback automático. |
| **Alcance mínimo** | GitHub Actions CD: build → test → scan → deploy staging → approval → deploy production → verify → rollback on failure |
| **Criterio de éxito** | Deploy a staging automático en cada merge a main, deploy a producción con un click y verificación post-deploy |
| **Riesgo si no se hace** | Deploy manual propenso a errores, sin auditoría de cambios, sin rollback automático |

---

### PW-I04: Migración baseline de Alembic desincronizada del esquema real

| Campo | Valor |
|-------|-------|
| **ID** | PW-I04 |
| **Categoría** | Infraestructura / Base de datos |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 2–3 días |
| **Dependencias** | Ninguna |
| **Descripción** | La migración `backend/migrations/versions/71175197a3d9_initial_schema.py` ("initial_schema", primera de la cadena de Alembic) no contiene ningún `op.create_table()` — solo `alter_column`/`drop_index`/`create_index` sobre tablas que asume ya existentes. El esquema real de la app se crea en cada arranque vía `Base.metadata.create_all(bind=engine)` (`backend/app/main.py:27`, también en `backend/app/db/init_db.py` y `backend/app/migrate.py`); Alembic nunca se ejecuta en el flujo de despliegue real (sin `alembic upgrade` en `Dockerfile`/`docker-compose.yml`/`run.sh`). Resultado: `alembic upgrade head` sobre una base de datos vacía falla con `relation "cop_layer_items" does not exist` (confirmado con `alembic upgrade head --sql` en modo offline, ver `docs/audit/19_CHANGES_APPLIED.md` sección 10). Además, `backend/migrations/001_add_audit_and_hash_columns.sql` (columnas de auditoría/hash + índices) es SQL manual fuera de la cadena de Alembic por completo. |
| **Alcance mínimo** | Generar una migración baseline real (p. ej. `alembic revision --autogenerate` contra una base de datos creada desde cero solo con `Base.metadata.create_all()`, revisando a mano el resultado) que incluya los `create_table` de todas las tablas base y, si se decide integrarlo, el contenido de `001_add_audit_and_hash_columns.sql`; luego decidir si Alembic reemplaza a `create_all()` como mecanismo de bootstrap en despliegue, o si se documenta explícitamente que `create_all()` sigue siendo la fuente de verdad y Alembic solo gestiona cambios incrementales post-bootstrap |
| **Criterio de éxito** | `alembic upgrade head` termina sin error sobre una base de datos completamente vacía (el job `backend-migration-test` de `.github/workflows/ci.yml`, hoy con `continue-on-error: true`, pasa a ser bloqueante) |
| **Riesgo si no se hace** | RSK-006 (`docs/audit/17_RISK_REGISTER.md`) sigue con el gap de fondo: cualquier intento real de usar Alembic para recuperar o reconstruir el esquema desde cero fallará; el test de migraciones en CI queda permanentemente en estado de fallo conocido en vez de proteger contra regresiones reales |

---

## 6. Documentación

### PW-D01: Architecture Decision Records (ADRs)

| Campo | Valor |
|-------|-------|
| **ID** | PW-D01 |
| **Categoría** | Documentación |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1 semana |
| **Dependencias** | Ninguna |
| **Descripción** | Documentar las decisiones de arquitectura clave en formato ADR: por qué se eligió FastAPI sobre Django, por qué Kafka sobre RabbitMQ, por qué pgvector, por qué spaCy, etc. |
| **Alcance mínimo** | 10–15 ADRs cubriendo: framework, message broker, database, NLP stack, auth, deployment, testing |
| **Criterio de éxito** | ADRs escritos para todas las decisiones arquitectónicas principales, revisados por el equipo |
| **Riesgo si no se hace** | Decisiones de arquitectura no documentadas, dificulta onboarding y mantenimiento |

---

### PW-D02: Runbooks Operacionales

| Campo | Valor |
|-------|-------|
| **ID** | PW-D02 |
| **Categoría** | Documentación |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-I01 |
| **Descripción** | Crear runbooks para escenarios operacionales comunes: restart de servicios, rotación de secretos, respuesta a incidentes, restore de backup, escalado manual. |
| **Alcance mínimo** | Runbooks para: restart completo, restore de DB, rotación de JWT_SECRET, respuesta a breach, escalado de recursos, Kafka consumer rebalance |
| **Criterio de éxito** | Runbooks completos, revisados, probados al menos una vez, accesibles para equipo de operaciones |
| **Riesgo si no se hace** | Operaciones manuales sin guía, errores en situaciones de estrés, knowledge loss |

---

### PW-D03: API Documentation (OpenAPI/Swagger)

| Campo | Valor |
|-------|-------|
| **ID** | PW-D03 |
| **Categoría** | Documentación |
| **Prioridad** | P3 |
| **Estado** | Abierto |
| **Esfuerzo estimado** | 3–5 días |
| **Dependencias** | Ninguna |
| **Descripción** | Revisar y completar documentación OpenAPI existente (FastAPI genera automática). Agregar descripciones detalladas, ejemplos, y códigos de error a todos los endpoints. |
| **Alcance mínimo** | Todos los endpoints con descripción, parámetros documentados, ejemplos de request/response, códigos de error documentados |
| **Criterio de éxito** | Swagger UI completo y navegable, todos los endpoints documentados, ejemplos funcionales |
| **Riesgo si no se hace** | Documentación API incompleta, dificulta integración con consumidores externos |

---

## 7. Tabla Resumen

| ID | Ítem | Categoría | Prioridad | Esfuerzo | Estado |
|----|------|-----------|-----------|----------|--------|
| PW-T01 | Tests Frontend (Vitest/Jest) | Testing | P1 | 2–4 sem | En progreso |
| PW-T02 | Tests E2E (Playwright) | Testing | P2 | 2–3 sem | Abierto |
| PW-T03 | Tests de Carga (Locust) | Testing | P2 | 1–2 sem | Abierto |
| PW-O01 | OpenTelemetry | Observabilidad | P2 | 1–2 sem | Abierto |
| PW-O02 | Grafana Dashboards | Observabilidad | P2 | 1–2 sem | Abierto |
| PW-O03 | Prometheus Endpoint | Observabilidad | P2 | 2–3 días | Cerrado |
| PW-S01 | Auditoría Formal (Pentest) | Seguridad | P1 | 2–4 sem | Abierto |
| PW-S02 | Compliance (Ley 29733) | Seguridad/Legal | P1 | 2–3 meses | Abierto |
| PW-S03 | Secret Management (Vault) | Seguridad | P2 | 1–2 sem | Abierto |
| PW-S04 | Penetration Testing | Seguridad | P2 | 1–2 sem | Abierto |
| PW-I01 | HA Deployment | Infraestructura | P1 | 2–4 sem | Abierto |
| PW-I02 | DR Site y Testing | Infraestructura | P1 | 2–3 sem | Abierto |
| PW-I03 | CD Pipeline | DevOps | P2 | 1–2 sem | Abierto |
| PW-I04 | Migración baseline de Alembic desincronizada | Infraestructura/BD | P1 | 2–3 días | Abierto |
| PW-D01 | Architecture Decision Records | Documentación | P2 | 1 sem | Abierto |
| PW-D02 | Runbooks Operacionales | Documentación | P2 | 1–2 sem | Abierto |
| PW-D03 | API Documentation | Documentación | P3 | 3–5 días | Abierto |

---

## 8. Dependencias entre Ítems

```
PW-T01 (Tests FE) ──────► PW-T02 (E2E)
                    │
                    └─────► PW-T03 (Load tests)
                    │
                    └─────► PW-I03 (CD Pipeline) ──► PW-I01 (HA) ──► PW-I02 (DR)

PW-O03 (Prometheus) ──────► PW-O02 (Grafana)

PW-S01 (Pentest formal) ──► PW-S04 (Penetration testing)

PW-I01 (HA) ──────────────► PW-D02 (Runbooks)
```

---

## 9. Orden de Ejecución Sugerido

| Semana | Ítems | Justificación |
|--------|-------|---------------|
| 1–2 | PW-T01, PW-O03 | Base de testing + métricas exportables |
| 3–4 | PW-I01 | HA es la brecha más crítica |
| 3–4 | PW-S01 | Iniciar booking de pentest (lead time) |
| 5–6 | PW-O01, PW-O02 | Observabilidad completa |
| 5–6 | PW-I02 | DR site después de HA |
| 7–8 | PW-S02 | Compliance (paralelo a seguridad) |
| 7–8 | PW-T02, PW-T03 | E2E y load tests después de HA |
| 9–10 | PW-S03, PW-S04 | Secret management + pentest results |
| 11–12 | PW-I03, PW-D01, PW-D02, PW-D03 | CD + documentación |
