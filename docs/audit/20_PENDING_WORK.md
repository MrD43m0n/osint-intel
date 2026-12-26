# 20. Trabajo Pendiente

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha** | Julio 2026 |
| **Estado** | Piloto avanzado / Preproducción |
| **Total ítems pendientes** | 26 (21 anteriores más PW-R25..R29 de la re-revisión del 2026-12-26; incluye PW-R05..R08 de la re-revisión de salida a producción del 2026-12-21; PW-R01..R04 cerrados) |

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
| **Nota de avance** | Framework instalado y funcionando (Vitest + React Testing Library + jsdom, `frontend/vitest.config.ts`, `frontend/src/test/setup.ts`). Ronda 3 (2026-12-05): se agregaron tests directos de las acciones async de los 3 stores Zustand que solo estaban cubiertos indirectamente — `useCopStore.test.ts` (8 tests), `useRiskStore.test.ts` (8 tests) y `useResourceStore.test.ts` (9 tests), todos mockeando el `*.service.ts` correspondiente con `vi.mock`. Ronda 4 (2026-12-07, ver sección 16 de `19_CHANGES_APPLIED.md`): se fijó `coverage.all: true` **de forma permanente** en `frontend/vitest.config.ts` (`provider: "v8"`, `include: ["src/**/*.{ts,tsx}"]`, excluyendo tests/setup/tipos) — a partir de ahora `npm run test:coverage` siempre reporta el número real sobre todo `frontend/src/`, sin ningún paso manual adicional ni truco temporal. Se agregó `useSitrepStore.test.ts` (12 tests: `fetchSitreps`/`getReport`/`getReportText`/`generateSitrep`/`downloadPdf` éxito y error, `clearSelection()`, `reset()`) y los 4 servicios que faltaban: `sitrep.service.test.ts` (7 tests), `datacrim.service.test.ts` (4 tests), `files.service.test.ts` (9 tests, incluye `FormData`/`File`), `layerData.service.test.ts` (2 tests). Total ahora: **17 archivos de test, 107 tests pasando** (`npm run test`). `npm run test:coverage` con `coverage.all: true` ya permanente: **13.69% statements (364/2658) / 8.62% branches (185/2145) / 12.9% funcs (120/930) / 14.41% lines (324/2247)** sobre todo `frontend/src/` — sube desde el 10.86% medido (de forma temporal) en la ronda 3, pero sigue muy por debajo del 40% del criterio de éxito. De los 4 stores de COP/SITREP: `useRiskStore` (88%), `useResourceStore` (81.25%) y ahora `useSitrepStore` (100%) están bien cubiertos; `useCopStore` sigue en 26.4% (sin tocar esta ronda), con la mayoría de sus ~25 acciones CRUD (geofences, layers, recomendaciones, ciclo de vida de incidentes) sin test propio. Los 4 servicios que faltaban (`sitrep`, `datacrim`, `files`, `layerData`) ya tienen test y la mayoría llega a ~100%. **Falta para cerrar** (la masa de código más grande sigue en 0%): `CopMap.tsx` y las capas de mapa (`GeofenceLayer`, `HeatmapLayer`, `RouteImpactLayer`, `CriticalAssetsLayer`, `LayerRenderer`), los paneles grandes de COP (`CriticalAssetManager`, `LayerAdminPanel`, `LayerControlPanel`, `LiveAlertToast`, `RecommendationsPanel`, `ResourcesPanel`, `SitrepGenerator`, `FileUpload`, `AlertCorrelationPanel`, `CopToolbar`, `IncidentDetailDrawer`, `TeamsManager`, `TimelinePanel`, `ScorePanel`), casi todas las páginas de `components/pages/` y `src/pages/` (solo `CopPage.tsx` y `LoginPage.tsx` tienen cobertura real hoy), el resto de acciones de `useCopStore`, `useDelitoStore.ts`/`useStore.ts` (0%), e `importToCop.ts`. `npm run test`, `npm run lint` (26 errores/15 warnings preexistentes no relacionados, confirmado contra `git stash`, ver `19_CHANGES_APPLIED.md` sección 16) y `npx tsc -b` (0 errores) corridos y verificados en esta ronda.<br>**Ronda 5 (2026-12-07, ver sección 18 de `19_CHANGES_APPLIED.md`):** `useCopStore.ts` pasó de 26.4% a **100% statements/funcs/lines, 87.5% branch** — se agregaron ~54 tests nuevos cubriendo sus ~25 acciones CRUD (geofences, layers, recomendaciones, ciclo de vida de incidentes). Con esto, los 4 stores principales de COP/SITREP quedan todos bien cubiertos. Total ahora: **161 tests pasando** (antes 107). Cobertura global de `frontend/src/`: statements 13.69%→**17.15%**, branches 8.62%→**8.95%**, funciones 12.9%→**16.88%**, líneas 14.41%→**17.8%** — sube pero sigue lejos del 40% del criterio de éxito; falta la masa grande de `CopMap.tsx`/capas de mapa/paneles de COP/páginas listada arriba. `npm run lint`/`npx tsc -b` sin regresiones. Hallazgo menor no corregido (fuera de alcance): `deleteIncident` está implementado en el store pero falta en la interfaz `CopState`.<br>**Ronda 6 (2026-12-14, ver sección 21 de `19_CHANGES_APPLIED.md`):** se cubrieron los 3 últimos archivos en 0% fuera de componentes/páginas: `useDelitoStore.ts` (100% statements/funcs, 87.1% branch), `useStore.ts` (90.15% statements, 87.1% funcs, 70.83% branch — lo no cubierto es `connectWebSocket()` interno) e `importToCop.ts` (100%). Total ahora: **224 tests pasando en 20 archivos** (antes 161). Cobertura global: statements 17.15%→**25.05%**, branches 8.95%→**14.26%**, funciones 16.88%→**21.39%**, líneas 17.8%→**25.81%**. Ya no queda ningún store/servicio existente en 0%; toda la cobertura restante para llegar al 40% depende de `CopMap.tsx`/capas de mapa/paneles grandes de COP/páginas (sin tocar). `npm run lint`/`npx tsc -b` sin regresiones.<br>**Ronda 7 (2026-12-14, ver sección 24 de `19_CHANGES_APPLIED.md`):** se cubrieron 3 páginas pequeñas/medianas sin test: `AuditPage.tsx` (96.77% statements), `UsersPage.tsx` (97.43%), `SitrepPage.tsx` (91.66%). Total ahora: **247 tests pasando en 23 archivos** (antes 224). Cobertura global: statements 25.05%→**29.42%**, branches 14.26%→**18.04%**, funciones 21.39%→**24.62%**, líneas 25.81%→**30.66%**. `npm run lint`/`npx tsc -b` sin regresiones. **Hallazgo real no corregido (candidato a ítem futuro):** `riskBadge()` en `SitrepPage.tsx` devuelve `STATUS_BADGE.informativo`, una clave que no existe en `STATUS_BADGE` (`types/status.ts`) — un reporte con `risk_level` null/undefined causaría un `TypeError` en producción al acceder a `.colors`. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`, `ResourcesPage`, `TasksPage`, `ConfigPage`, `ProfilePage`).<br>**Ronda 8 (2026-12-14, ver sección 28 de `19_CHANGES_APPLIED.md`):** se corrigió el bug de `STATUS_BADGE.informativo` (agregada la clave que faltaba, con test de regresión) y se cubrieron `ResourcesPage.tsx` (64.44% statements), `TasksPage.tsx` (88.73%), `ConfigPage.tsx` (100%). Total ahora: **280 tests pasando en 26 archivos** (antes 247). Cobertura global: statements 29.42%→**33.78%**, branches 18.04%→**23.07%**, funciones 24.62%→**29.13%**, líneas 30.66%→**35.42%**. `npm run lint`/`npx tsc -b` sin regresiones. **Hallazgo real nuevo, no corregido:** en `ResourcesPage.tsx`, el `<select>` de "Seleccionar incidente" sobrescribe por error el id usado para controlar qué panel de asignación está abierto, por lo que el panel se cierra solo antes de poder confirmar — `assignResource` nunca se invoca en la práctica desde la UI. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`, `ProfilePage`).<br>**Ronda 9 (2026-12-14, ver sección 31 de `19_CHANGES_APPLIED.md`):** se corrigió el bug de asignación de `ResourcesPage.tsx` (nuevo estado `selectedIncidentId` separado de `showAssign`) con tests de regresión, y se cubrió `ProfilePage.tsx` (91.37% statements). Total ahora: **289 tests pasando en 27 archivos** (antes 280). Cobertura global: statements 33.78%→**36.13%**, branches 23.07%→**24.89%**, funciones 29.13%→**30.32%**, líneas 35.42%→**38.08%**. `npm run lint`/`npx tsc -b` sin regresiones. Ya no queda ningún hallazgo de bug conocido sin corregir. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`).<br>**Ronda 10 (2026-12-14, ver sección 34 de `19_CHANGES_APPLIED.md`):** se cubrieron `RiskAnalyticsPage.tsx` (98% statements) y `BomberosPage.tsx` (100% statements, primer componente del proyecto que usa `react-leaflet` directamente — se mockeó el módulo completo para jsdom). Total ahora: **321 tests pasando en 29 archivos** (antes 289). Cobertura global: statements 36.13%→**41.05%** (ya supera el 40% en esta métrica puntual), branches 24.89%→**30.02%**, funciones 30.32%→**35.48%**, líneas 38.08%→**43.46%**. `npm run lint`/`npx tsc -b` sin regresiones. **Hallazgos reales nuevos, no corregidos:** en `BomberosPage.tsx` el renderizado de marcadores usa `inc.lat!`/`inc.lng!` sin filtrar coordenadas nulas (a diferencia de `FitBounds`, que sí filtra); en `RiskAnalyticsPage.tsx` el selector de región es cosmético, no filtra nada. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y `DelitoUnificadoPage`/`SutranPage`/`NoticiasPage`/`MilitaresPage`/`SismosCnatUnificadoPage`.<br>**Ronda 11 (2026-12-14, ver sección 38 de `19_CHANGES_APPLIED.md`):** se corrigió el bug de marcadores nulos de `BomberosPage.tsx` (filtro antes de mapear, con test actualizado) y se cubrió `DelitoUnificadoPage.tsx` (100% statements, mockeando `DelitoMap`/`CrimeHeatmap`). Total ahora: **337 tests pasando en 30 archivos** (antes 321). Cobertura global: statements 41.05%→**42.73%**, branches 30.02%→**31.81%**, funciones 35.48%→**37.91%**, líneas 43.46%→**45.4%**. `npm run lint`/`npx tsc -b`/`npm run test:e2e` (8 passed) sin regresiones. Ya no queda ningún hallazgo de bug conocido sin corregir. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y `SutranPage`/`NoticiasPage`/`MilitaresPage`/`SismosCnatUnificadoPage`.<br>**Ronda 12 (2026-12-15, ver sección 40 de `19_CHANGES_APPLIED.md`):** se cubrieron `SutranPage.tsx` (100% statements) y `NoticiasPage.tsx` (89.81% statements). Total ahora: **363 tests pasando en 32 archivos** (antes 337). Cobertura global: statements 42.73%→**49.3%**, branches 31.81%→**39.72%**, funciones 37.91%→**43.71%**, líneas 45.4%→**52.02%** — salto grande por ser 2 páginas grandes que pasaron de 0% a ~100%. `npm run lint`/`npx tsc -b` sin regresiones. Todas las métricas ya están en o cerca del 40% del criterio de éxito. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y `MilitaresPage`/`SismosCnatUnificadoPage`.<br>**Ronda 13 (2026-12-15, ver sección 43 de `19_CHANGES_APPLIED.md`):** se cubrieron las 2 últimas páginas OSINT sin test: `MilitaresPage.tsx` (94.28% statements) y `SismosCnatUnificadoPage.tsx` (89.26% statements). Total ahora: **398 tests pasando en 34 archivos** (antes 363). Cobertura global: statements 49.3%→**59.89%**, branches 39.72%→**50.39%**, funciones 43.71%→**52.63%**, líneas 52.02%→**62.32%** — **las 4 métricas ya superan cómodamente el 40%** del criterio de éxito. El orquestador corrigió de paso 1 error de lint nuevo que el subagente no detectó (parámetro sin usar en un mock de `fetch` tipado). **Hallazgo real no corregido:** `getTsunamiLabel()` en `SismosCnatUnificadoPage.tsx` clasifica mal "Cancelación de Alerta de Tsunami" como "ALERTA" en vez de "Cancelada" (orden de `includes()` incorrecto), con test de regresión que fija el comportamiento actual. Queda `CopMap.tsx`/capas de mapa y los paneles grandes de `components/cop/` como el gap restante más grande.<br>**Ronda 14 (2026-12-15, ver sección 47 de `19_CHANGES_APPLIED.md`):** se corrigió el bug de `getTsunamiLabel()` de la ronda anterior (reordenadas las condiciones, test actualizado) y se cubrieron 3 paneles pequeños de COP sin test: `CommandKpiCards.tsx`, `RecommendationsPanel.tsx` (ambos 100%) y `ResourcesPanel.tsx` (100% statements, 83.33% branch). Total ahora: **411 tests pasando en 37 archivos** (antes 398). Cobertura global: statements 59.89%→**60.83%**, branches 50.39%→**51.88%**, funciones 52.63%→**53.92%**, líneas 62.32%→**63.17%**. `npm run lint`/`npx tsc -b`/`npm run test:e2e` (11 passed) sin regresiones. Ya no queda ningún hallazgo de bug conocido sin corregir. Queda `CopMap.tsx`/capas de mapa y los paneles grandes restantes de COP (`LayerAdminPanel`, `CriticalAssetManager`, `LayerItemsManager`, `IncidentDetailDrawer`, `LayerRenderer`) como el gap más grande.<br>**Ronda 15 (2026-12-15, ver sección 49 de `19_CHANGES_APPLIED.md`):** se cubrieron 3 paneles más de COP: `SitrepGenerator.tsx`/`CopToolbar.tsx` (100%) y `FileUpload.tsx` (95% statements). Total ahora: **441 tests pasando en 40 archivos** (antes 411). Cobertura global: statements 60.83%→**63.49%**, branches 51.88%→**53.65%**, funciones 53.92%→**56.82%**, líneas 63.17%→**65.83%**. **Corrección de baseline de lint:** se descubrió y corrigió que `frontend/eslint.config.js` no excluía `coverage/`, lo que inflaba el conteo histórico de warnings en 4 (archivos JS del reporte HTML de cobertura siendo linteados por error) — agregado `coverage` a `globalIgnores`; el baseline real de aquí en adelante es **26 errores/11 warnings**, no 26/15. Queda `CopMap.tsx`/capas de mapa y los paneles grandes restantes (`LayerAdminPanel`, `CriticalAssetManager`, `LayerItemsManager`, `IncidentDetailDrawer`, `LayerRenderer`, `LayerControlPanel`, `GeofenceLayer`, `CriticalAssetsLayer`, `CorrelationPanel`, `RiskScorePanel`). |

---

### PW-T02: Tests E2E (Playwright)

| Campo | Valor |
|-------|-------|
| **ID** | PW-T02 |
| **Categoría** | Testing |
| **Prioridad** | P2 |
| **Estado** | En progreso |
| **Esfuerzo estimado** | 2–3 semanas |
| **Dependencias** | PW-T01 (testing framework base) |
| **Descripción** | Configurar Playwright para tests end-to-end que validen flujos completos de usuario: login, visualización de dashboard, ingesta de datos, visualización de eventos. |
| **Alcance mínimo** | Flujos críticos: auth → dashboard → eventos → alertas. Mock de servicios externos (CNAT, noticias). |
| **Criterio de éxito** | Tests E2E ejecutándose en CI con < 5% flakiness |
| **Riesgo si no se hace** | Flujos completos de usuario no validados antes de producción |
| **Nota de avance (2026-12-14, ronda 6, ver sección 22 de `19_CHANGES_APPLIED.md`)** | Bootstrap inicial: `@playwright/test` instalado, `frontend/playwright.config.ts` (proyecto único Chromium, `webServer` con build+preview propios), `frontend/e2e/login.spec.ts` con 2 tests reales (login exitoso/fallido, red mockeada con `page.route()`, sin backend real), job `frontend-e2e` no bloqueante en CI. `npm run test:e2e` → 2 passed. Se corrigió además una regresión real que este bootstrap introdujo: Vitest intentaba recolectar `e2e/*.spec.ts` con su propio runner y fallaba — se agregó `test.exclude` a `vitest.config.ts` para excluir `e2e/**`. Falta: cobertura de flujos críticos reales (dashboard/COP, eventos, alertas, SITREP, recursos), `storageState` para no repetir el login mock en cada spec, y evaluar pasar el job de CI a bloqueante una vez que la suite crezca.<br>**Ronda 7 (2026-12-14, ver sección 25 de `19_CHANGES_APPLIED.md`):** se agregó `frontend/e2e/dashboard.spec.ts` (2 tests): tras login, navegación al módulo COP real (`/cop`, vía el botón de sidebar — la ruta por defecto post-login es `/mapadelito`, no COP) con KPIs/incidentes mockeados, y un caso con datos vacíos confirmando que la página no se rompe. `npm run test:e2e` → 4 passed (2+2). Falta el flujo de eventos/alertas para completar el alcance mínimo del ítem.<br>**Ronda 8 (2026-12-14, ver sección 29 de `19_CHANGES_APPLIED.md`):** se agregó `frontend/e2e/events.spec.ts` (2 tests): tras login, la app aterriza en `/mapadelito` por defecto y renderiza el "Mapa del Delito" con datos mockeados, y un caso con datos vacíos. `npm run test:e2e` → 6 passed (2+2+2). Falta solo el flujo de "alertas" para completar el alcance mínimo del ítem.<br>**Ronda 9 (2026-12-14, ver sección 32 de `19_CHANGES_APPLIED.md`):** se agregó `frontend/e2e/alerts.spec.ts` (2 tests), usando `page.routeWebSocket()` para simular un mensaje `critical_alert.created` y confirmar el toast de `LiveAlertToast`. `npm run test:e2e` → 8 passed (2+2+2+2). **Con esto el alcance mínimo del ítem queda completo** (auth → dashboard → eventos → alertas), pero el criterio de éxito formal ("< 5% flakiness en CI") sigue sin confirmarse — requiere que esto corra de verdad en GitHub Actions (job `frontend-e2e`, hoy no bloqueante). No se cierra el ítem todavía. Pendiente para rondas futuras: `storageState`, más flujos (SITREP, recursos, tareas), y evaluar bloquear el job de CI.<br>**Ronda 13 (2026-12-15, ver sección 44 de `19_CHANGES_APPLIED.md`):** se agregó `frontend/e2e/sitrep.spec.ts` (3 tests): listado con contador, selección de reporte con detalle, y generar un SITREP nuevo con refetch. `npm run test:e2e` → 11 passed (8+3). Falta: descarga de PDF, copiar al portapapeles, variantes de `scope`, y los módulos de Recursos/Tareas sin cobertura E2E.<br>**Ronda 15 (2026-12-15, ver sección 50 de `19_CHANGES_APPLIED.md`):** se agregaron `frontend/e2e/resources.spec.ts` y `frontend/e2e/tasks.spec.ts` (2 tests cada uno): listado con contador y una interacción (crear recurso / completar tarea) con refetch. `npm run test:e2e` → 15 passed (11+4). Falta cobertura E2E de los módulos de fuentes OSINT individuales, Analítica de Riesgo, y el flujo de administración. |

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
| **Estado** | En progreso |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | Ninguna |
| **Descripción** | Integrar OpenTelemetry para distributed tracing a través del pipeline Kafka (Ingesta → NLP → Event → Risk) y requests HTTP. |
| **Alcance mínimo** | Auto-instrumentation de FastAPI, SQLAlchemy, Redis, Kafka. Exportación a Jaeger o collector OTLP. |
| **Criterio de éxito** | Traces completas visibles desde request HTTP hasta resultado de risk engine |
| **Riesgo si no se hace** | Difícil diagnosticar latencia y fallos en pipeline multi-step |
| **Nota de avance (2026-12-07)** | Implementado `backend/app/core/tracing.py`: `setup_tracing(app, engine)` configura un `TracerProvider` (`service.name=osint-intel-backend`) e instrumenta FastAPI/SQLAlchemy/Redis vía los paquetes oficiales `opentelemetry-instrumentation-*`; exporta por OTLP/HTTP si `OTEL_EXPORTER_OTLP_ENDPOINT` está definido, por consola en `development` si no, o sin exportador en cualquier otro entorno (nunca lanza, degrada a warning). Se llama desde el `lifespan` de `app/main.py`. Se agregaron spans manuales (`start_span()`) en los 3 consumers Kafka del pipeline en vivo (`streaming/nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py`), enlazados por el atributo `pipeline.trace_id` (el trace id propio del proyecto, no uno de OTel). **No se despliega ningún collector** (Jaeger/OTLP) — eso sigue pendiente, requiere tocar infraestructura/`docker-compose.yml` fuera de este alcance — y **no hay propagación de contexto distribuido real** entre los 3 consumers (corren en threads del mismo proceso, comunicados por Kafka con payloads planos; cada span es independiente, correlacionado solo por el atributo `pipeline.trace_id`, no por un trace de OTel compartido). Por eso el criterio de éxito ("traces completas visibles desde request HTTP hasta resultado de risk engine") no está confirmado end-to-end todavía. Ver detalle en `docs/audit/19_CHANGES_APPLIED.md`, sección 17.<br>**Ronda 5 (2026-12-07, ver sección 20 de `19_CHANGES_APPLIED.md`):** se cerró el gap de propagación de contexto entre los 3 consumers. El cliente Kafka real del proyecto es `kafka-python`, que soporta headers nativos de mensaje — se usó `opentelemetry.propagate.inject()`/`.extract()` con headers W3C (`traceparent`/`tracestate`) en vez de un campo extra en el payload JSON. `start_span()` en `backend/app/core/tracing.py` ahora acepta un `parent_context` opcional; cada consumer extrae el contexto del mensaje entrante y lo inyecta en el mensaje que produce hacia el siguiente topic. El atributo propio `pipeline.trace_id` se conserva sin cambios. Verificado con un test nuevo que usa `InMemorySpanExporter` para confirmar `trace_id` compartido y relación parent/child real entre spans simulados de producer/consumer (10 tests de tracing pasando, 3 nuevos). **Sigue sin cerrarse** el criterio de éxito completo: (1) el primer productor del pipeline (`raw-items`) todavía no inyecta headers de tracing, así que el trace real no arranca desde la request HTTP que originó la ingesta; (2) sigue sin desplegarse un collector real (Jaeger/Tempo) para verlo visualmente — requiere `docker-compose.yml` con confirmación explícita del usuario.<br>**Ronda 6 (2026-12-14, ver sección 23 de `19_CHANGES_APPLIED.md`):** se cerró el gap (1). `routes/raw_items.py` (`ingest_stream()`) ahora inyecta headers de tracing reusando el span activo de la request HTTP (auto-instrumentado por FastAPI); `ingestion_service.py` (`ingest_real_to_kafka()`, invocada por el scheduler y por el endpoint `ingest-real`) ahora abre su propio span por item e inyecta headers también. A nivel de código, la propagación queda completa de extremo a extremo: request HTTP → `raw_items` → `nlp_consumer` → `event_consumer` → `risk_consumer`, todo correlacionado por un mismo `trace_id` de OTel real. **Único gap restante:** (2) sigue sin desplegarse un collector real — requiere `docker-compose.yml` con confirmación explícita del usuario. |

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
| **Estado** | En progreso |
| **Esfuerzo estimado** | 1–2 semanas |
| **Dependencias** | PW-T01 (tests en CI) |
| **Descripción** | Implementar pipeline de continuous deployment: deploy automático a staging, deploy a producción con approval manual, rollback automático. |
| **Alcance mínimo** | GitHub Actions CD: build → test → scan → deploy staging → approval → deploy production → verify → rollback on failure |
| **Criterio de éxito** | Deploy a staging automático en cada merge a main, deploy a producción con un click y verificación post-deploy |
| **Riesgo si no se hace** | Deploy manual propenso a errores, sin auditoría de cambios, sin rollback automático |
| **Nota de avance (2026-12-14, ronda 7, ver sección 27 de `19_CHANGES_APPLIED.md`)** | Bootstrap inicial: nuevo job `cd-publish-images` en `.github/workflows/ci.yml` que construye y publica las imágenes Docker del backend/frontend a GHCR (`:latest` + `:sha-<short>`) en cada push a `main`, solo tras pasar `backend-test`/`frontend-lint`. `continue-on-error: true` hasta confirmación real en CI (sin Docker disponible en este entorno local para verificarlo). Sin ningún paso de deploy real todavía. Falta: entorno de staging real (bloqueante), deploy automático a staging, approval manual para producción (GitHub Environments), deploy a producción con verificación post-deploy, rollback automático. |

---

### PW-I04: Migración baseline de Alembic desincronizada del esquema real

| Campo | Valor |
|-------|-------|
| **ID** | PW-I04 |
| **Categoría** | Infraestructura / Base de datos |
| **Prioridad** | P1 |
| **Estado** | En progreso |
| **Esfuerzo estimado** | 2–3 días |
| **Dependencias** | Ninguna |
| **Descripción** | La migración `backend/migrations/versions/71175197a3d9_initial_schema.py` ("initial_schema", primera de la cadena de Alembic) no contiene ningún `op.create_table()` — solo `alter_column`/`drop_index`/`create_index` sobre tablas que asume ya existentes. El esquema real de la app se crea en cada arranque vía `Base.metadata.create_all(bind=engine)` (`backend/app/main.py:27`, también en `backend/app/db/init_db.py` y `backend/app/migrate.py`); Alembic nunca se ejecuta en el flujo de despliegue real (sin `alembic upgrade` en `Dockerfile`/`docker-compose.yml`/`run.sh`). Resultado: `alembic upgrade head` sobre una base de datos vacía falla con `relation "cop_layer_items" does not exist` (confirmado con `alembic upgrade head --sql` en modo offline, ver `docs/audit/19_CHANGES_APPLIED.md` sección 10). Además, `backend/migrations/001_add_audit_and_hash_columns.sql` (columnas de auditoría/hash + índices) es SQL manual fuera de la cadena de Alembic por completo. |
| **Alcance mínimo** | Generar una migración baseline real (p. ej. `alembic revision --autogenerate` contra una base de datos creada desde cero solo con `Base.metadata.create_all()`, revisando a mano el resultado) que incluya los `create_table` de todas las tablas base y, si se decide integrarlo, el contenido de `001_add_audit_and_hash_columns.sql`; luego decidir si Alembic reemplaza a `create_all()` como mecanismo de bootstrap en despliegue, o si se documenta explícitamente que `create_all()` sigue siendo la fuente de verdad y Alembic solo gestiona cambios incrementales post-bootstrap |
| **Criterio de éxito** | `alembic upgrade head` termina sin error sobre una base de datos completamente vacía (el job `backend-migration-test` de `.github/workflows/ci.yml`, hoy con `continue-on-error: true`, pasa a ser bloqueante) |
| **Riesgo si no se hace** | RSK-006 (`docs/audit/17_RISK_REGISTER.md`) sigue con el gap de fondo: cualquier intento real de usar Alembic para recuperar o reconstruir el esquema desde cero fallará; el test de migraciones en CI queda permanentemente en estado de fallo conocido en vez de proteger contra regresiones reales |
| **Nota de avance** | (2026-12-05) Se reescribió `upgrade()`/`downgrade()` de `71175197a3d9_initial_schema.py` (mismo `revision`/`down_revision`, cadena intacta) con los `create_table`/`drop_table` de las 31 tablas base (todas excepto `uploaded_files`, que sigue creándola `fd8e2c1a4b5f` justo después). El contenido se generó con `alembic revision --autogenerate` apuntando a una SQLite vacía usada solo como "pizarra en blanco" (truco documentado en `docs/audit/19_CHANGES_APPLIED.md` sección 13), y se corrigió a mano: `sa.UUID()` → `postgresql.UUID(as_uuid=True)` y `astext_type=Text()` → `astext_type=sa.Text()` (ambos artefactos de que SQLite no tiene esos tipos nativos). Se descartaron los `alter_column`/`drop_index`/`create_index` originales del archivo: se verificó que, aplicados después del `create_table` nuevo, fallan (`create_index` duplicado sobre índices que el propio `create_table` ya deja creados, y `drop_constraint` sobre una FK — `cop_operational_tasks_incident_id_fkey` — que ya no existe en el modelo actual). De paso se corrigieron dos bugs reales en `backend/app/models/__init__.py` (faltaban `User` y `AuditLog` en los imports del paquete, invisibles para cualquier código que haga `import app.models` en vez de importar los submódulos sueltos uno por uno, como hace `app/main.py`) y en `backend/migrations/env.py` (su `target_metadata` no incluía `c2_graph.py` ni `external_event.py`, dejando esas 6 tablas invisibles para `alembic --autogenerate`); ahora `env.py` hace `import app.models` (el paquete completo) en vez de listar submódulos a mano. Verificado localmente con una SQLite nueva (ver sección 13 de `19_CHANGES_APPLIED.md`): `alembic upgrade head` → `downgrade base` → `upgrade head` corre de punta a punta sin "relation does not exist" ni "already exists", usando dos shims *solo de verificación* (fuera del repo) para dos piezas genuinamente Postgres-específicas que SQLite no soporta (`postgresql.JSONB` y `CREATE EXTENSION "uuid-ossp"` de `fd8e2c1a4b5f`) — **no** es prueba contra Postgres real. **Falta para cerrar** (no se cierra el ítem todavía): (1) confirmación real en el job `backend-migration-test` de CI (`.github/workflows/ci.yml`) la próxima vez que esto se pushee — ese job sigue en `continue-on-error: true` hasta tener ese resultado real; (2) decisión sobre `backend/migrations/001_add_audit_and_hash_columns.sql`: no se integró a la cadena de Alembic en esta ronda — se verificó que es *redundante* con el estado actual de los modelos (`content_hash`/`pipeline_trace_id`/`correlation_id`/`outcome` y los índices compuestos de `cop_incidents` ya están en `app/models/event.py`, `raw_item.py`, `audit_log.py`, `cop.py`, y por tanto ya en el `create_table` de esta migración baseline), por lo que aplicarlo contra una BD bootstrapeada desde esta migración sería un no-op inocuo (tiene `IF NOT EXISTS`) pero no se decidió formalmente si eliminarlo, integrarlo como migración histórica, o dejarlo documentado como legado; (3) una vez (1) esté confirmado, pasar el job de CI a bloqueante (quitar `continue-on-error: true`). `ruff check backend/migrations/` no introduce errores nuevos (el archivo de migración mantiene los mismos 5 errores de boilerplate preexistentes — `UP035`/`I001`/`UP007`, iguales a los de `fd8e2c1a4b5f`; `env.py` mejoró de 15 a 7 errores combinados). `pytest -m "service or core"` corrido: 2 fallos preexistentes no relacionados (`tests/test_metrics.py`, por `ModuleNotFoundError: sentence_transformers` en el entorno, archivo que no se tocó en esta ronda), 3 pasan.<br>**Ronda 5 (2026-12-07, ver sección 19 de `19_CHANGES_APPLIED.md`):** se resolvió la decisión (2) pendiente sobre `backend/migrations/001_add_audit_and_hash_columns.sql`. Grep en todo el repo confirmó que está muerto en el flujo real de despliegue (solo documentado como comando manual en `backend/migrations/README.md`, no se ejecuta desde `run.sh`/`Dockerfile`/`docker-compose.yml`/CI). Se decidió conservarlo (no borrarlo) y marcarlo con un comentario de cabecera de legado/superseded explicando que su contenido ya está cubierto por la migración baseline corregida. `ruff`/`pytest` sin regresiones. **Único pendiente real para cerrar el ítem:** la confirmación (1) del job `backend-migration-test` de CI contra Postgres real la próxima vez que esto se pushee.<br>**Revisión de salida a producción (2026-12-19, `22_PRODUCTION_READINESS.md`, hallazgo CON-11):** confirmado contra **Postgres real** en una base temporal vacía (`osint_migtest`, creada y borrada): `alembic upgrade head` aplica `71175197a3d9` y `fd8e2c1a4b5f` sin errores (33 tablas) y `alembic check` → "No new upgrade operations detected". Falta solo endurecer el job de CI (que hoy no llega a correr por PR-19) y el `stamp head` de bases existentes (PR-37). |

---

### PW-R01 a PW-R04: Hallazgos de la revisión de salida a producción (2026-12-19)

Origen: skill `/revision-produccion`, informe completo con evidencia en `docs/audit/22_PRODUCTION_READINESS.md` (veredicto NO-GO). Se registran agrupados por lote de corrección; cada `PR-*` se detalla en ese informe. Se corrigen con `/revision-produccion corregir <lote>` y solo con aprobación del usuario; los cambios a archivos de producción requieren OK explícito por archivo.

| ID | Lote | Hallazgos (`22_PRODUCTION_READINESS.md`) | Prioridad | Toca producción | Criterio de éxito |
|----|------|------------------------------------------|-----------|-----------------|-------------------|
| PW-R01 | Seguridad crítica (código) | PR-01 auto-registro admin, PR-02 SITREP/C2 sin auth, PR-07 escrituras sin rol, PR-10 refresh como access, PR-13 lockout erróneo, PR-12 rate limiter fail-open, PR-29 `/ai/query` 500, PR-45 | P1 | no | Peticiones sin token o con rol `viewer` a escrituras → 401/403 (tests de autorización nuevos); `register` ignora `role`; refresh rechazado como access |
| PW-R02 | Arranque y despliegue | PR-03 driver Postgres, PR-04 imagen frontend, PR-05 `.env` en imagen, PR-06 compose de producción, PR-22, PR-11 IP real tras proxy, PR-21 imagen backend, PR-23 healthcheck, PR-09 contraseña admin por defecto | P1 | **sí** | Ambas imágenes construyen y arrancan con healthcheck OK; sin secretos en la imagen; sin puertos internos expuestos ni contraseñas por defecto (G8, G11) |
| PW-R03 | Funcionalidad visible | PR-16 Datacrim colgado, PR-15 capas COP, PR-14 pipeline Kafka, PR-18 lock de `source_cache`, PR-30, PR-24, PR-25 WebSockets, PR-17 SUTRAN (decisión del usuario) | P1 | parcial | `/mapadelito` y `/cop` cargan sin errores; grupo Kafka `Stable` consumiendo; p95 < 300 ms cacheado con 20 concurrentes (G6, G12) |
| PW-R04 | Calidad y CI | PR-19 CI rojo, PR-20 tests no herméticos, PR-34 lint frontend, PR-31 `@cached`, PR-46 | P2 | sí (CI) | `pytest` completo sin cuelgues ni fallos, eslint y ruff en verde, CI verde sin `continue-on-error` en jobs críticos (G2, G3, G10) |

Las Medias/Bajas restantes (PR-08, PR-26–PR-28, PR-32, PR-33, PR-35–PR-47, lote 5) se gestionan desde el informe 22 y se promoverán a `PW-*` si se decide abordarlas.

**Estado tras la re-revisión del 2026-12-21:** PW-R01..R04 cerrados en lo esencial. Lo que quedó de ellos pasa a PW-R05..R08: PR-10 → PW-R06; PR-06, PR-11, PR-21 → PW-R07; restos de PR-15 y PR-16 → PW-R05; PR-29 (regresión) → PW-R05.

### PW-R05 a PW-R08: Hallazgos de la re-revisión de salida a producción (2026-12-21)

Origen: `/revision-produccion` sobre `8168bf2`, informe en `docs/audit/22_PRODUCTION_READINESS.md` (veredicto NO-GO: 2 Bloqueantes, 9 Altas). Mismo procedimiento: `/revision-produccion corregir <lote>` y OK explícito por archivo de producción.

| ID | Lote | Hallazgos (`22_PRODUCTION_READINESS.md`) | Prioridad | Toca producción | Criterio de éxito |
|----|------|------------------------------------------|-----------|-----------------|-------------------|
| PW-R05 | 6. Bloqueantes y funcionalidad | PR-48 colisión de caché (`/mapadelito` se cae), PR-49 `/sutran/rutas-alternas` congela la API, PR-50 WebSockets sin eventos, PR-29 `/ai/query` 500, PR-54 sesión cerrada por 429 y límite por IP, PR-61 500 con ids inválidos, restos de PR-16 y PR-15 | P1 | solo `maxmemory` de Redis | `/mapadelito` carga sin ErrorBoundary; ninguna ruta GET con 5xx; `/health/live` < 100 ms mientras se sirven rutas pesadas; eventos en vivo llegan al COP (G5, G6) |
| PW-R06 | 7. Seguridad (código) | PR-51 registro público (decisión), PR-09 admin por defecto, PR-27 `validate_production` eludible, PR-10 revocación, PR-55 política de contraseñas, PR-56 lockout en ventana fija, PR-57 docs y lecturas públicas, PR-68 permisos de viewer | P1 | `.env.example`, `run.sh` | Sin credenciales por defecto; `validate_production()` rechaza `ENV` desconocido y configuraciones débiles con tests; registro según la decisión (G8) |
| PW-R07 | 8. Despliegue | PR-52 tokens en logs, PR-06 perfil de producción, PR-53 TLS (decisión), PR-58, PR-59, PR-65 nginx, PR-11 XFF, PR-21 multi-stage, PR-60 compose, PR-39 CI, PR-38 restore, PR-37 stamp de Alembic | P1 | **sí** | `docker compose -f docker-compose.yml -f docker-compose.prod.yml up` arranca con `ENV=production` y healthchecks verdes; 0 tokens en logs; CI sin `continue-on-error` salvo mypy (G10, G11) |
| PW-R08 | 9. Rendimiento y resto | PR-32 pipeline en worker, PR-33, PR-63, PR-64, PR-62, PR-36, PR-41, PR-43, PR-44, PR-47, PR-66, PR-67, PR-69, PR-70 | P2 | parcial | p95 < 300 ms cacheado con 20 usuarios concurrentes; respuestas paginadas (G12) |

**Decisiones de 2026-12-23 (cierre de pendientes):**
- PR-53 (TLS): diferido. Todo corre en red interna y local; si se expone fuera de la red, reabrir. Riesgo aceptado.
- PR-06 (Kafka): PLAINTEXT aceptado en red interna. El perfil de producción no publica Kafka al host.
- PR-43 (retención): desactivada hasta la revisión legal (PW-S02).
- PR-67 (tokens en `localStorage`): aceptado con CSP como mitigación. Migración a cookies httpOnly queda como tarea aparte.
- PR-33 (sismos y mapa): sin paginación por ahora. Riesgo aceptado.
- DB_PASSWORD=osint: aceptado solo para este entorno de desarrollo. Un despliegue real debe usar otra contraseña (PW-R06).
- Worker: healthcheck propio con latido en archivo (`94b8b11`).
- Fuente Inter autoalojada; CSP sin Google Fonts (`0a851e6`).
- Pendiente de verificar: el perfil de producción no se ha levantado de punta a punta, porque exige valores de producción reales.

---

## 6. Documentación

### PW-D01: Architecture Decision Records (ADRs)

| Campo | Valor |
|-------|-------|
| **ID** | PW-D01 |
| **Categoría** | Documentación |
| **Prioridad** | P2 |
| **Estado** | En progreso |
| **Esfuerzo estimado** | 1 semana |
| **Dependencias** | Ninguna |
| **Descripción** | Documentar las decisiones de arquitectura clave en formato ADR: por qué se eligió FastAPI sobre Django, por qué Kafka sobre RabbitMQ, por qué pgvector, por qué spaCy, etc. |
| **Alcance mínimo** | 10–15 ADRs cubriendo: framework, message broker, database, NLP stack, auth, deployment, testing |
| **Criterio de éxito** | ADRs escritos para todas las decisiones arquitectónicas principales, revisados por el equipo |
| **Riesgo si no se hace** | Decisiones de arquitectura no documentadas, dificulta onboarding y mantenimiento |
| **Nota de avance (2026-12-14, ronda 8, ver sección 30 de `19_CHANGES_APPLIED.md`)** | Primer lote: `docs/adr/` creado con README índice + 5 ADRs (MADR simplificado) sobre decisiones reales de las 7 rondas anteriores (testing frontend, observabilidad, migraciones Alembic, bootstrap de CD, persistencia de Redis), cada uno citando la sección exacta de `19_CHANGES_APPLIED.md` que lo sustenta y marcando explícitamente las inferencias no documentadas. **No cubre** las decisiones arquitectónicas originales del proyecto (FastAPI, Kafka, pgvector, spaCy, etc. — sin evidencia documental de una evaluación real de alternativas); eso queda para una ronda futura.<br>**Ronda 11 (2026-12-14, ver sección 39 de `19_CHANGES_APPLIED.md`):** 2 ADRs más: `0006` (migración `python-jose`→`PyJWT`, RSK-010) y `0007` (integración del clasificador ML al pipeline de streaming, RSK-007). 7 ADRs en total. Sigue pendiente el resto del alcance original (decisiones arquitectónicas originales del proyecto). |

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
| **Estado** | En progreso |
| **Esfuerzo estimado** | 3–5 días |
| **Dependencias** | Ninguna |
| **Descripción** | Revisar y completar documentación OpenAPI existente (FastAPI genera automática). Agregar descripciones detalladas, ejemplos, y códigos de error a todos los endpoints. |
| **Alcance mínimo** | Todos los endpoints con descripción, parámetros documentados, ejemplos de request/response, códigos de error documentados |
| **Criterio de éxito** | Swagger UI completo y navegable, todos los endpoints documentados, ejemplos funcionales |
| **Riesgo si no se hace** | Documentación API incompleta, dificulta integración con consumidores externos |
| **Nota de avance (2026-12-14, ronda 10, ver sección 36 de `19_CHANGES_APPLIED.md`)** | Primer lote: 22 endpoints documentados (`summary`/`description`/`responses`/`Query` con descripción) en 6 de los 29 routers totales: `auth.py` (7), `raw_items.py` (5), `health.py` (3), `metrics.py` (1), `users.py` (5), `audit.py` (1). Solo metadata, ninguna lógica tocada. Schema OpenAPI real generado sin error (`app.openapi()`); `ruff` sin regresiones (incluso bajó 2 hallazgos preexistentes). Quedan 23 routers pendientes para rondas futuras. |
| **Nota de avance (2026-12-14, ronda 11, ver sección 37 de `19_CHANGES_APPLIED.md`)** | Segundo lote: 59 endpoints documentados en los 6 routers centrales del módulo COP/SITREP: `events.py` (3), `alerts.py` (3), `kpis.py` (1), `dashboard.py` (1), `cop.py` (33), `sitrep.py` (18). Solo metadata, ninguna lógica tocada. Schema OpenAPI real generado sin error; `ruff` sin regresiones (idéntico al baseline, 107=107). Acumulado: 81 endpoints en 12 de 29 routers. Quedan 17 routers pendientes. |
| **Nota de avance (2026-12-15, ronda 12, ver sección 41 de `19_CHANGES_APPLIED.md`)** | Tercer lote: 25 endpoints documentados en 6 routers de fuentes OSINT peruanas: `datacrim.py` (11), `bomberos.py` (4), `sutran.py` (4), `sismos.py` (2), `cnat.py` (2), `militares.py` (2). Ninguno recibió `responses={...}` porque ninguno lanza `HTTPException` real (todos capturan y devuelven fallback con 200) — documentado explícitamente en vez de inventar códigos de error. Schema OpenAPI real generado sin error; `ruff` sin regresiones (61=61). Acumulado: 106 endpoints en 18 de 29 routers. Quedan 11 routers pendientes. |
| **Nota de avance (2026-12-15, ronda 13, ver sección 45 de `19_CHANGES_APPLIED.md`)** | Cuarto lote: 19 endpoints en `ml.py` (3), `ai.py` (2), `admin.py` (7), `files.py` (5), `mapa.py` (1), `noticias.py` (2). Schema OpenAPI real generado sin error; `ruff` sin regresiones (47=47). Acumulado: 125 endpoints en 24 de 29 routers. Quedan exactamente **5 routers pendientes** (confirmado con grep directo, no por conteo acumulado): `nlp.py`, `activity.py`, `event_types.py`, `sources.py`, `entities.py`. **Hallazgo de seguridad real no corregido:** en `files.py`, cualquier usuario autenticado puede descargar o borrar archivos subidos por otro usuario (sin chequeo de rol ni de autoría) — candidato a ítem futuro de seguridad. **Corregido en la ronda 14 (ver abajo), solo para el borrado.** |
| **Nota de avance (2026-12-15, ronda 14, ver sección 48 de `19_CHANGES_APPLIED.md`)** | Quinto y último lote: 6 endpoints en `nlp.py`, `activity.py`, `event_types.py`, `sources.py` (2), `entities.py`. **Corrección de conteo:** el proyecto tiene en realidad **30 routers reales** (no 29, cifra usada por error desde la ronda 10) — confirmado contando archivos y `include_router(...)` en `app/main.py`. Con este lote, los 30 routers reales ya tienen `summary=` (confirmado con `grep -L "summary=" app/routes/*.py` → sin salida). 131 endpoints documentados en total. **No se cierra el ítem** porque falta el requisito de "ejemplos funcionales" de request/response (hoy es mayormente descripción textual, sin `examples=` explícitos) — único trabajo real pendiente para una ronda futura. |
| **Nota de avance (2026-12-15, ronda 15, ver sección 51 de `19_CHANGES_APPLIED.md`)** | Primer lote de ejemplos explícitos (`examples=`/`content.example`): `auth.py` (7 endpoints) y `raw_items.py` (5 endpoints), vía `ConfigDict(json_schema_extra=...)` en los schemas Pydantic de `auth`. Schema OpenAPI real generado sin error; `ruff` sin regresiones (29=29, tras corregir un intento inicial que sí introducía errores). Quedan 28 de 30 routers sin ejemplos explícitos. |

---

## 7. Tabla Resumen

| ID | Ítem | Categoría | Prioridad | Esfuerzo | Estado |
|----|------|-----------|-----------|----------|--------|
| PW-T01 | Tests Frontend (Vitest/Jest) | Testing | P1 | 2–4 sem | En progreso (2026-12-24): 473 tests en 43 archivos, `npm run test` bloqueante en CI. Cobertura medida: líneas 66,7% global; media 40,6% en 30 archivos críticos (LoginPage 91%, CopPage 73%, DelitoUnificadoPage 100%). No existe un componente `Dashboard`: la ruta `/` redirige a `/mapadelito`. Brecha: capas de COP (`components/cop/`) en 0% |
| PW-T02 | Tests E2E (Playwright) | Testing | P2 | 2–3 sem | En progreso (2026-12-24): 15 E2E (login, dashboard, eventos, alertas, sitrep, tareas, recursos) pasan en local; 45/45 en 3 repeticiones (0% inestabilidad medida). Job bloqueante en CI. Falta ejecutar la ruta completa contra el backend real |
| PW-T03 | Tests de Carga (Locust) | Testing | P2 | 1–2 sem | Medido (2026-12-24) con RATE_LIMIT_ENABLED=false en dev: 50 usuarios 2 min: 2898 peticiones, 0 fallos, p95 agregado 39 ms. 100 usuarios 2 min: 5813 peticiones, 0 fallos, p95 agregado 76 ms, ~49 req/s. Sin saturacion observada en este rango. Pendiente: restaurar el rate limit en dev y decidir si se repite a mayor carga |
| PW-O01 | OpenTelemetry | Observabilidad | P2 | 1–2 sem | En progreso |
| PW-O02 | Grafana Dashboards | Observabilidad | P2 | 1–2 sem | Abierto |
| PW-O03 | Prometheus Endpoint | Observabilidad | P2 | 2–3 días | Cerrado |
| PW-S01 | Auditoría Formal (Pentest) | Seguridad | P1 | 2–4 sem | Abierto |
| PW-S02 | Compliance (Ley 29733) | Seguridad/Legal | P1 | 2–3 meses | Abierto |
| PW-S03 | Secret Management (Vault) | Seguridad | P2 | 1–2 sem | Abierto |
| PW-S04 | Penetration Testing | Seguridad | P2 | 1–2 sem | Abierto |
| PW-I01 | HA Deployment | Infraestructura | P1 | 2–4 sem | Abierto |
| PW-I02 | DR Site y Testing | Infraestructura | P1 | 2–3 sem | Abierto |
| PW-I03 | CD Pipeline | DevOps | P2 | 1–2 sem | En progreso |
| PW-I04 | Migración baseline de Alembic | Infraestructura/BD | P1 | 2–3 días | Cerrado (2026-12-23): decisión de diseño: `create_all()` es la fuente de verdad del esquema al arrancar; Alembic gestiona cambios incrementales. Job `backend-migration-test` bloqueante y verde en las últimas 6 ejecuciones de main. El SQL `001_add_audit_and_hash_columns.sql` no se integra en Alembic (sin efecto en el arranque) |
| PW-R01 | Revisión prod. — seguridad crítica | Seguridad | P1 | 2–4 días | Cerrado (verificado 2026-12-21; PR-10 restante en PW-R06) |
| PW-R02 | Revisión prod. — arranque y despliegue | Infraestructura | P1 | 3–5 días | Cerrado en lo esencial (G11 sí; PR-23 worker con healthcheck propio aplicado `94b8b11`; PR-06, PR-11, PR-21 restantes en PW-R07; PR-09 en PW-R06) |
| PW-R03 | Revisión prod. — funcionalidad visible | Funcional/Rendimiento | P1 | 3–5 días | Cerrado en lo esencial (restos de PR-15 y PR-16 en PW-R05) |
| PW-R04 | Revisión prod. — calidad y CI | Testing/DevOps | P2 | 3–5 días | Cerrado (G2 y G3 sí; CI verde) |
| PW-R05 | Re-revisión prod. — bloqueantes y funcionalidad | Funcional/Rendimiento | P1 | 3–5 días | Cerrado en código y con tope de memoria de Redis (19_CHANGES_APPLIED §78); falta solo el recorrido en navegador de `/mapadelito` con sesión iniciada |
| PW-R06 | Re-revisión prod. — seguridad (código) | Seguridad | P1 | 3–5 días | En progreso (2026-12-23): PR-27 y PR-68 verificados; PR-51 cerrado por defecto; PR-10 corregido (refresh no admitido como access), revocación abierta; PR-57 docs ocultas fuera de desarrollo; PR-09 requiere rotar la contraseña expuesta en historial (`c0a47c1`, `backend/.env.example`); PR-55 con mínimo de 10 caracteres (sin reglas de complejidad); PR-56 ventana fija aceptada |
| PW-R07 | Re-revisión prod. — despliegue | Infraestructura | P1 | 3–5 días | En progreso (2026-12-23): perfil de producción aplicado (`0a851e6`); PR-53 TLS diferido por red interna y PR-06 Kafka PLAINTEXT aceptados como riesgo; resto de la lista sin tocar en esta tanda |
| PW-R08 | Re-revisión prod. — rendimiento y resto | Rendimiento/Deuda | P2 | 1–2 sem | En progreso (2026-12-23). Cerrados en código: PR-32, PR-33 (backend; frontend sismos y mapa aceptado), PR-44, PR-47, PR-62 (centinela; sin DLQ), PR-63, PR-64 (clientes reutilizados, logs JSON en prod; `/health/ready` sin Kafka por diseño), PR-66, PR-69, PR-70 (threadpool), PR-41 (compose pasa `backend/.env`). Aceptados: PR-43, PR-67. Abiertos: PR-36 (feeds RSS rotos, dependen de fuentes externas) y PR-41 (documentar 21 variables de `config.py`) |
| PW-D01 | Architecture Decision Records | Documentación | P2 | 1 sem | En progreso |
| PW-D02 | Runbooks Operacionales | Documentación | P2 | 1–2 sem | Abierto |
| PW-D03 | API Documentation | Documentación | P3 | 3–5 días | En progreso |
| PW-R20 | Perfil de producción arranca (PR-71) | Release | P0 | 1 día | Abierto (re-revisión 2026-12-24, Bloqueante). Acción del usuario: `CORS_ORIGINS` en `.env` raíz y rotar `DB_PASSWORD` (24+ caracteres) con `ALTER USER` en `osint_db`. Luego `docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q`. Re-verificado 2026-12-26: sigue abierto; además `ADMIN_USERNAME` de `backend/.env` es un nombre que producción rechaza |
| PW-R21 | ENV fail-closed (PR-72) | Seguridad | P1 | 1 día | En progreso (2026-12-24): default de `ENV` cambiado a `production` en `backend/app/core/config.py`. Verificado: suite completa 416 passed, 19 skipped; ruff app limpio; backend dev sigue healthy con ENV=development. Pendiente: `docker-compose.yml` no se ha tocado (requiere OK por archivo si se quiere fijar ENV en el base). 2026-12-26: `ENV` vacío todavía equivale a desarrollo (PR-84, PW-R28) |
| PW-R22 | Restore validado antes del DROP (PR-73) | Operación | P1 | 2 días | Cerrado en código (2026-12-26): restore en base temporal, intercambio solo si pasa; probado con backup bueno, vacío, SQL roto y corrupto. Antes (2026-12-24): `gzip -t` antes de cualquier acción en `scripts/restore.sh` (sale con código 3 sin tocar la base). Prueba en base temporal: backup corrupto rc 3 y base intacta; backup válido restaura. Pendiente: permisos de REL-4 solo verificables en Linux. 2026-12-26: permisos 700/600 confirmados en Linux; reabierto como Alta, porque un gzip válido con SQL roto o vacío deja la base sin tablas (diff probado, sin aplicar) |
| PW-R23 | Un solo proceso uvicorn (PR-74, confirma PR-32) | Rendimiento | P1 | 2–3 sem | Abierto (Alta). Separar pipeline y APScheduler de la API; luego varios workers. Techo medido de unas 24 req/s. 2026-12-26: 2 workers en `aff7cfb`, techo de 34,8 a 50-54 req/s; no cerrar hasta PR-76, PR-78, PR-79 y PR-81 (PW-R25) |
| PW-R24 | Pipeline sin eventos ni alertas (PR-75) | Funcional | P0 | 2–3 días | Cerrado en código (2026-12-26, lote I, sin commit): 12 de 12 mensajes con Kafka y worker reales en entorno temporal; ver 19 §123 |
| PW-R25 | Varios workers y estabilidad (PR-76, PR-77, PR-78, PR-79, PR-81, PR-82) | Funcional/Rendimiento | P1 | 3–5 días | En curso (2026-12-26): PR-76, 77, 78, 79, 81 y 82 cerrados en código con pruebas; PR-79 aplicado con OK del usuario en `backend/Dockerfile`. Quedan PR-73, 80 y 83 en la tabla de Altas. |
| PW-R26 | Funcionalidad: adjuntos, IA, timeline, Datacrim (PR-80, PR-83, PR-89, PR-90, PR-99) | Funcional | P1 | 2–3 días | Abierto (2 Altas, 3 Medias). Lote K; PR-99 (calibración del riesgo) requiere decisión |
| PW-R27 | Operación: migraciones, README, CI, backups, imágenes (PR-91 a PR-95) | Release | P2 | 3–5 días | Abierto (Medias). Lote L, junto con PR-73 (PW-R22) |
| PW-R28 | Seguridad (PR-84 a PR-88) | Seguridad | P2 | 2–4 días | Abierto (Medias). Lote M |
| PW-R29 | Rendimiento y Bajas (PR-96, PR-97, PR-98) | Rendimiento/Deuda | P3 | 1–2 sem | Abierto. Lote N |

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
