# REPORTE DE REPARACIÓN — OSINT INTEL (SACCOE)

Rama de trabajo: `fix/saccoe-reparacion` (base `main` @ `61bafcc`).
Fecha: 2026-10-13.
Alcance: 6 fases ordenadas, sin pérdida de datos, con funcionalidad nueva detrás
de flags apagados por defecto. **No se hizo `push`.** Todos los cambios están en
commits locales sobre la rama.

---

## 1. Resumen ejecutivo

| Área | Línea base | Final | Estado |
|---|---|---|---|
| Tests backend (sin `test_e2e`/`test_integration`) | 172 passed, 2 failed, 3 skipped | **218 passed, 2 failed, 3 skipped** | ✅ mismos 2 fallos preexistentes, +46 tests |
| `npx tsc --noEmit` | exit 0 | **exit 0** | ✅ |
| `npm run build` | OK | **OK** | ✅ |
| `npm run lint` | 43 problems (32 err, 11 warn) | **43 problems (32 err, 11 warn)** | ✅ sin regresión |
| Conteo de filas | ver §6 | **idéntico + 2 tablas nuevas vacías** | ✅ sin `DELETE`/`DROP` |

Los 2 fallos preexistentes son `tests/routes/test_alerts.py::test_alerts_filter_by_severity`
(IndexError) y `tests/routes/test_auth.py::test_register_success` (AssertionError);
no se tocaron y no aumentaron. Los 3 `skipped` también son preexistentes.

Commits (un commit por fase):

```
fbc21e9  chore: checkpoint antes de reparación
d1232ef  fix(fase1): endurecer control de acceso y roles
8cce641  fix(fase2): reparar pipeline Kafka (contratos, tipado de riesgo, DLQ)
e567493  feat(fase3): integrar spaCy bajo flag NLP_USE_SPACY con fallback regex
249cd6e  feat(fase4): puente external_events -> events (solo lectura, idempotente)
9b5b5bf  feat(fase5): evaluacion de geocercas con alertas por transicion
e15a756  feat(fase6): RAG robusto y cliente LLM opcional
```

---

## 2. Fase 1 — Control de acceso y roles (`d1232ef`)

**Problema**: endpoints de escritura accesibles a cualquier usuario autenticado
(incluso `viewer`), `/uploads` servido sin autenticación, archivos accesibles
por cualquier usuario, y `/auth/refresh` con secreto/validación laxa.

**Cambios backend**
- `app/core/auth.py`: `get_current_user` rechaza tokens `type=="refresh"` (401) y
  tolera tokens sin `type` con warning; nuevo `write_requires_analyst` (permite
  lectura a todos, exige `analyst`+ para métodos no-GET → 403).
- `app/routes/auth.py`: `/auth/refresh` usa `get_jwt_secret()`.
- `app/routes/{sitrep,cop,alerts}.py`: dependencia `write_requires_analyst`.
- `app/routes/c2_enhanced.py`: router pasa a `get_current_user`; 11 mutaciones →
  `require_role("analyst")`; `/seed-risk-demo` → admin; `/risk/evaluate/*` con auth.
- `app/routes/raw_items.py`: `/ingest-demo`, `/ingest-stream`, `/ingest-real` → admin.
- `app/routes/ml.py`: `/ml/train` → admin.
- `app/services/file_service.py`: `_is_admin`, `_can_access`, `safe_storage_path`
  (resuelve con `Path.resolve` y valida que quede dentro de `UPLOAD_DIR`;
  ownership por usuario).
- `app/routes/files.py`: ownership; 404 para archivos ajenos.
- `app/main.py`: `/uploads` solo si `UPLOADS_PUBLIC=true` (se registra warning si
  está activo); recomendado usar `/api/files/{id}/download`.

**Cambios frontend**
- Nuevo `src/utils/roles.ts` (`roleLevel`, `canMutate`, `useCanMutate`;
  admin=3, analyst=2, viewer=1) y `src/components/ui/ForbiddenToast.tsx`
  (escucha `osint:forbidden`, banner 5 s).
- `src/utils/api.ts`: `FORBIDDEN_EVENT`, `notifyForbidden()`; notifica en 403
  tanto en `apiFetch` como en `ApiClient.handleResponse`.
- `src/App.tsx`: monta `<ForbiddenToast />`.
- Gating con `useCanMutate` (disabled + tooltip "Se requiere rol analyst o
  superior" / "Solo lectura") en `pages/CopResourcePage.tsx`,
  `pages/ResourcesPage.tsx`, `pages/TasksPage.tsx`,
  `components/cop/FileUpload.tsx`, `components/cop/CopMap.tsx`.

**Flags**: `UPLOADS_PUBLIC` (default `true` para preservar comportamiento;
recomendado `false`).

**Tests nuevos**: `backend/tests/routes/test_access_control.py` (8 casos).

---

## 3. Fase 2 — Pipeline Kafka (`8cce641`)

**Problema**: consumidores sin contratos (mensajes corruptos pasaban), riesgo
tratado como string (`classify_risk(str)`) que rompía el mapeo, alertas
duplicadas, sin DLQ ni commit manual.

**Cambios**
- Nuevo `app/services/streaming/contracts.py`: modelos Pydantic v2 por topic
  (`raw-items`, `nlp-results`, `event-results`, `risk-results`, `alerts`) +
  `validate()` + `event_type_from()`.
- `nlp_consumer.py`: deriva `event_type`/`language` con fallback, valida,
  envía a DLQ, commit manual.
- `event_consumer.py`: valida contrato, `rollback()` en error, DLQ, commit manual.
- `risk_consumer.py`: `float(risk_result["score"])`, `classify_risk(float)`,
  una sola alerta vía `maybe_generate_alert` con dedupe `event_id+severity`,
  respeta `ALERT_MIN_RISK_LEVEL`.
- `risk_engine/engine.py`: `maybe_generate_alert(..., min_level, dedupe)`;
  `generate_alert_if_needed` conserva comportamiento siempre-crea (`dedupe=False`);
  helpers `level_ge`, `ALERT_LEVELS`.
- `core/kafka_consumer.py`: `enable_auto_commit=not KAFKA_MANUAL_COMMIT`,
  `consumer_timeout_ms=CONSUMER_TIMEOUT_MS` (30000), `send_to_dlq`,
  `commit_if_manual`.
- `core/kafka_producer.py`: `produce_raw`.
- `core/kafka_config.py`: `CONSUMER_TIMEOUT_MS`, `DLQ_SUFFIX=".dlq"`, `dlq_topic()`.

**Flags**: `KAFKA_MANUAL_COMMIT` (default `false`), `ALERT_MIN_RISK_LEVEL`
(default `informativo`).

**Tests nuevos**: `backend/tests/test_streaming_contracts.py` (9 casos).
**E2E**: `backend/scripts/e2e_pipeline_test.py` publicó un mensaje sintético
`[PRUEBA-SACCOE]` (fuente `prueba_saccoe`) a través del pipeline real
(zookeeper+kafka+redis levantados temporalmente y **vueltos a detener**);
resultado: **Event id=18 + una sola Alert id=25**.

---

## 4. Fase 3 — spaCy (`e567493`)

**Problema**: NER sólo con expresiones regulares; no había extracción de
entidades real ni detección de idioma/tipo de evento.

**Cambios**
- `app/services/nlp_service.py`: `_get_spacy_nlp()` con `lru_cache(maxsize=1)` e
  import perezoso (nunca lanza; si `NLP_USE_SPACY` off o falla → `None`);
  `extract_spacy_entities()` con `nlp.pipe()`; `_classify_event_type()` con import
  diferido de `classify_event`; `nlp_analyze()` añade `language`, `entities_spacy`,
  `event_type`, `nlp_engine` **sin tocar claves existentes** (incluido el
  early-return de texto vacío); `analyze()` wrapper intacto.
- `streaming/contracts.py` y `nlp_consumer.build_nlp_result` propagan
  `entities_spacy`/`nlp_engine`.

**Flags**: `NLP_USE_SPACY` (default `false`), `SPACY_MODEL`
(default `es_core_news_sm`, documentado en `.env.example`). Si spaCy/modelo no
está disponible, cae a regex (comportamiento previo).

**Tests nuevos**: `backend/tests/test_nlp_spacy.py` (5 casos, incluye ejecución
real de spaCy).

---

## 5. Fase 4 — Puente `external_events` → `events` (`249cd6e`)

**Problema**: 1573 filas en `external_events` sin ser procesadas por el motor.

**Cambios**
- **Tabla nueva** `external_event_links` (modelo `ExternalEventLink`):
  `id`, `external_event_id` (único, indexado), `event_id` (nullable), `status`
  (`pending|success|skipped|error`), `error`, `bridged_at`, `created_at`,
  `updated_at`. Se crea con `Base.metadata.create_all` al arrancar.
- `app/services/external_bridge_service.py`:
  `bridge_external_events(db, since, limit, source, dry_run=True)` — lee **solo**
  `external_events`, es idempotente por `external_event_id` (omite los ya
  enlazados con `success`), omite registros sin título/descripción, en `dry_run`
  solo cuenta + devuelve muestras (no escribe); en modo real usa
  `event_engine.process_event` con `pipeline_trace_id=f"bridge:{ext.id}"`,
  registra el enlace y hace commit por ítem (rollback + `error` si falla).
  No crea incidentes del COP ni alertas directamente (las alertas surgen del
  pipeline si corresponde). `run_bridge_cycle()` usa
  `EXTERNAL_BRIDGE_SINCE_HOURS`/`EXTERNAL_BRIDGE_MAX_ROWS`.
- `app/routes/admin.py`: `POST /admin/bridge/external-events?since=&limit=&source=&dry_run=true`
  (router ya exige `admin`).
- `app/main.py`: job periódico opcional con APScheduler **solo si
  `EXTERNAL_BRIDGE_ENABLED=true`**.

**Flags**: `EXTERNAL_BRIDGE_ENABLED` (false), `EXTERNAL_BRIDGE_INTERVAL_MINUTES`
(30), `EXTERNAL_BRIDGE_MAX_ROWS` (200), `EXTERNAL_BRIDGE_SINCE_HOURS` (48).
`dry_run` por defecto `true`.

**Tests nuevos**: `backend/tests/test_external_bridge.py` (5 casos).
**Verificación real**: dry run sobre 5 `external_events` → 5 candidatos, 0
escrituras.

---

## 6. Fase 5 — Geocercas (`9b5b5bf`)

**Problema**: geocercas guardadas pero nunca evaluadas; sin alertas.

**Cambios**
- **Tabla nueva** `cop_geofence_states` (modelo `GeofenceState`):
  `id`, `geofence_id` (FK `cop_geofences`, CASCADE), `entity_type`,
  `entity_id`, `inside`, `updated_at`, `created_at`; única por
  `(geofence_id, entity_type, entity_id)`.
- `app/services/geofence_service.py`:
  - Geometría GeoJSON con orden **[lng, lat]**: `circle` (`center` + `radius` en
    metros, haversine), `Polygon` y `MultiPolygon` con huecos vía `shapely` si
    está instalado, o **ray casting puro** (sin dependencias) si no.
  - Evalúa incidentes y unidades propias con coordenadas (y eventos si
    `GEOFENCE_EVAL_EVENTS_ENABLED=true`).
  - Alerta **solo en transiciones** entrada/salida, comparando contra el último
    estado guardado; la primera observación registra estado sin alertar.
  - Emite WS `critical_alert.created` (evento que **`LiveAlertToast` ya consume**
    en `frontend/src/components/cop/LiveAlertToast.tsx:22`) solo si
    `GEOFENCE_ALERTS_ENABLED=true` y la geocerca tiene `alert_on_entry`/`alert_on_exit`.
- `app/routes/admin.py`: `POST /admin/geofences/evaluate?broadcast=true`.

**Flags**: `GEOFENCE_ALERTS_ENABLED` (false), `GEOFENCE_EVAL_EVENTS_ENABLED` (false).

**Tests nuevos**: `backend/tests/test_geofence_service.py` (9 casos: geometría
+ transiciones).

---

## 7. Fase 6 — RAG + LLM opcional (`e15a756`)

**Problemas**: la búsqueda pgvector fallaba siempre (extensión `vector` no
instalada) y, al fallar dentro de la transacción, **no se hacía `rollback()`**,
dejando la sesión abortada y rompiendo el fallback con
`InFailedSqlTransaction`. Además `search_active_incidents` consultaba tablas y
columnas inexistentes (`incidents`, `priority`, `location_name`), y el conteo de
riesgo crítico buscaba el string `"[CRITO]"` (nunca coincidía).

**Cambios**
- `app/services/rag_service.py`:
  - `_vector_extension_available()` detecta `pgvector` (no la instala) y cachea;
    si no existe, va directo al fallback.
  - `rollback()` en el `except` de `search_similar_events`.
  - Fallback coseno en memoria sobre los últimos `RAG_RECENT_EVENTS_LIMIT` eventos.
  - `search_active_incidents` corregido a `cop_incidents` con columnas reales
    (`incident_type`, `severity`, `location_text`, filtra `deleted_at IS NULL`).
  - Corrige `"[CRITO]"` → `"[CRITICO]"`.
  - `build_rag_context` tolerante a fallos (cada búsqueda con `try/except` +
    rollback; nunca propaga error → **nunca HTTP 500**).
  - `RagResponse` añade `fuentes`, `mode`, `notice` (sin quitar campos).
- Nuevo `app/services/llm_client.py`: `generate_with_llm()` con proveedores
  `none` (default → plantilla), `ollama`, `openai_compatible`, `anthropic`
  (estos dos últimos solo con `LLM_API_KEY`); timeouts configurables; **nunca
  lanza** (siempre cae a plantilla con aviso). Prompt en español, exige usar solo
  el contexto, citar IDs y responder `"No hay información suficiente en los
  datos disponibles."` cuando no hay contexto; prohíbe recomendar decisiones.
- `app/routes/ai.py`: `/ai/query` responde con `modo`, `fuentes`, `aviso`
  **además** de `answer`, `events_found`, `incidents_found`, `alerts_found`,
  `sources` (contrato retrocompatible; no se construyó UI nueva).

**Flags**: `RAG_RECENT_EVENTS_LIMIT` (200), `LLM_PROVIDER` (`none`),
`LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` (vacío), `LLM_TIMEOUT_SECONDS` (20).

**Tests nuevos**: `backend/tests/test_rag_llm.py` (10 casos).
**Verificación real**: `rag_query` contra la DB → 5 eventos, 5 alertas,
`modo="plantilla"`, sin error de transacción.

---

## 8. Conteo de filas (antes → después)

Todas las filas existentes se conservaron. Las dos únicas tablas nuevas
(`external_event_links`, `cop_geofence_states`) están vacías (0 filas).

| Tabla | Antes | Después |
|---|---|---|
| alerts | 20 | 21 (E2E Fase 2: +1 Alert id=25) |
| events | 17 | 18 (E2E Fase 2: +1 Event id=18) |
| audit_logs | 36 | 36 |
| c2_campaign_detections | 2 | 2 |
| cop_critical_assets | 147 | 147 |
| cop_incident_sources | 6 | 6 |
| cop_incident_updates | 1 | 1 |
| cop_incidents | 1 | 1 |
| cop_operational_layers | 14 | 14 |
| cop_own_units | 7 | 7 |
| cop_route_impacts | 4 | 4 |
| external_events | 1573 | 1573 |
| users | 1 | 1 |
| **external_event_links** | — | **0 (nueva)** |
| **cop_geofence_states** | — | **0 (nueva)** |
| (resto) | 0 | 0 |

`external_events` por fuente: militares 985, bomberos 387, noticias 145,
sutran 47, sismos 9 (sin cambios).

**Filas de prueba creadas por el E2E**: `Event id=18`, `Alert id=25`
(fuente `prueba_saccoe`, marcador `[PRUEBA-SACCOE]`). Para retirarlas, usar el
**soft delete** desde la UI (papelera / `DELETE` del endpoint correspondiente),
que marca `deleted_at`; no se recomienda borrado físico.

---

## 9. Matriz endpoint → rol

| Endpoint(s) | Método | Rol mínimo |
|---|---|---|
| `/auth/login`, `/auth/refresh`, `/auth/me` | POST/GET | público / token |
| `/events`, `/alerts` (GET), `/kpis`, `/activity`, `/nlp`, `/entities`, `/sources`, `/event-types` | GET | autenticado |
| `/alerts/*` (mutaciones), `/c2` COP (mutaciones), `/sitrep` (mutaciones) | POST/PUT/DELETE | **analyst+** |
| `/c2/enhanced/*` (11 mutaciones) | POST/PUT/DELETE | **analyst+** |
| `/c2/.../seed-risk-demo`, `/risk/evaluate/*` | POST | **admin** |
| `/raw-items/ingest-demo`, `/ingest-stream`, `/ingest-real` | POST | **admin** |
| `/ml/train` | POST | **admin** |
| `/files/*` (GET/POST/DELETE) | varios | autenticado + ownership |
| `/uploads/*` | GET | solo si `UPLOADS_PUBLIC=true` |
| `/admin/*` (incluye `bridge/external-events`, `geofences/evaluate`) | varios | **admin** |
| `/users/*`, `/audit/*` | varios | **admin** |
| `/ai/query`, `/ai/suggestions` | POST/GET | autenticado |

`write_requires_analyst` permite lectura (GET/HEAD/OPTIONS) a cualquier usuario
autenticado y exige `analyst`+ para el resto (403 para `viewer`).

---

## 10. Comandos de verificación (`curl`)

Variables: `BASE=http://localhost:8000` (o el host/puerto reales).

1. **SITREP anónimo → 401**
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" -X POST "$BASE/api/sitrep/generate"
   ```

2. **Viewer borra recurso → 403** (con token de rol `viewer`)
   ```bash
   curl -s -o /dev/null -w "%{http_code}\n" -X DELETE "$BASE/api/c2/own-units/<ID>" \
     -H "Authorization: Bearer <TOKEN_VIEWER>"
   ```

3. **Mensaje sintético → alerta** (Fase 2; requiere Kafka/Redis levantados)
   ```bash
   cd backend && python scripts/e2e_pipeline_test.py
   ```

4. **Puente dry_run** (Fase 4; autorizado como admin)
   ```bash
   curl -s -X POST "$BASE/admin/bridge/external-events?limit=5&dry_run=true" \
     -H "Authorization: Bearer <TOKEN_ADMIN>"
   ```

5. **Alerta de geocerca** (Fase 5; requiere `GEOFENCE_ALERTS_ENABLED=true` y una
   geocerca con `alert_on_entry`/`alert_on_exit`)
   ```bash
   curl -s -X POST "$BASE/admin/geofences/evaluate?broadcast=true" \
     -H "Authorization: Bearer <TOKEN_ADMIN>"
   ```

6. **`/ai/query` → 200 con fuentes** (Fase 6)
   ```bash
   curl -s -X POST "$BASE/ai/query" \
     -H "Authorization: Bearer <TOKEN_ANALYST>" -H "Content-Type: application/json" \
     -d '{"query":"¿Qué eventos de alto riesgo hay en Lima?"}'
   ```
   Respuesta incluye `answer`, `sources`, `modo` (p. ej. `"plantilla"`),
   `fuentes` y `aviso`.

---

## 11. Cómo revertir

1. **Código**: revertir por commit, en orden inverso, sobre la rama:
   ```bash
   git revert e15a756   # fase6
   git revert 9b5b5bf   # fase5
   git revert 249cd6e   # fase4
   git revert e567493   # fase3
   git revert 8cce641   # fase2
   git revert d1232ef   # fase1
   ```
   (También se puede volver a `fbc21e9` con un `git reset --hard fbc21e9`
   **solo si no se ha hecho push** y se acepta perder los commits.)

2. **Datos**: restaurar desde los backups de la Fase 0 con `pg_restore` dentro
   del contenedor (las utilidades no están en el host):
   ```bash
   docker exec -i osint_db pg_restore -U <user> -d <db> --clean --if-exists \
     < backups/pre-reparacion-20261011-1428.dump
   ```
   Archivos subidos: `backups/upload-pre-reparacion-20261011-1428.tar.gz`.
   `.env`: `backups/env-pre-reparacion-20261011-1428.backup`.

Las tablas nuevas (`external_event_links`, `cop_geofence_states`) son inofensivas
si quedan; si se desea eliminarlas tras revertir, hacerlo de forma explícita y
consciente (no forma parte de esta reparación).

---

## 12. Pendientes y decisiones abiertas

- **Gap preexistente rate-limiter / Redis**: `core/rate_limiter.py` devuelve
  siempre `RedisRateLimiter`; con Redis caído permite todo, con Redis arriba
  aplica límites reales y algunos tests de auth (`test_login_*`, `test_register_*`)
  fallan con 429 por falta de aislamiento. **La suite final se corrió con Redis
  detenido (condición de línea base).** Es un problema de aislamiento de tests,
  no de la reparación.
- **Bug `FileUpload.tsx`**: la previsualización `<img>` no envía el header
  `Authorization`, por lo que la imagen no cargará si `/uploads` está protegido.
  Pendiente de resolver (p. ej. usar blob autenticado o URL firmada).
- **`test_integration.py`** no es ejecutable: requiere la base de pruebas
  `osint_db_test` (no existe). Sus fixtures usan `create_all`/`drop_all`, por lo
  que **solo** deben apuntar a una base de pruebas separada, nunca a la principal.
- Funcionalidad nueva apagada por defecto: `NLP_USE_SPACY=false`,
  `EXTERNAL_BRIDGE_ENABLED=false`, `GEOFENCE_ALERTS_ENABLED=false`,
  `GEOFENCE_EVAL_EVENTS_ENABLED=false`, `LLM_PROVIDER=none`. Activarlas en
  producción es una **decisión operativa** (y requiere proveedor LLM/credenciales).
- Recomendación de seguridad: poner `UPLOADS_PUBLIC=false` (queda en `true` para
  preservar comportamiento) y ejecutar el rate-limiter con Redis para tasas reales.
- El conteo de eventos/incidentes/alertas en la respuesta de plantilla de
  `generate_answer_from_context` es aproximado (lógica de conteo heredada); no
  afecta al contrato. Los conteos exactos están en `events_found`,
  `incidents_found`, `alerts_found`.

---

## 13. Archivos principales tocados/creados

**Nuevos**: `backend/app/models/external_event_link.py`,
`backend/app/services/external_bridge_service.py`,
`backend/app/services/geofence_service.py`,
`backend/app/services/llm_client.py`,
`backend/app/services/streaming/contracts.py`,
`backend/scripts/e2e_pipeline_test.py`,
`backend/tests/routes/test_access_control.py`,
`backend/tests/test_streaming_contracts.py`,
`backend/tests/test_nlp_spacy.py`,
`backend/tests/test_external_bridge.py`,
`backend/tests/test_geofence_service.py`,
`backend/tests/test_rag_llm.py`,
`frontend/src/utils/roles.ts`,
`frontend/src/components/ui/ForbiddenToast.tsx`.

**Modificados**: `backend/app/core/{auth,config,kafka_config,kafka_consumer,kafka_producer,rate_limiter}.py`,
`backend/app/routes/{admin,ai,auth,c2_enhanced,cop,files,ml,raw_items,sitrep,alerts}.py`,
`backend/app/services/{file_service,nlp_service,rag_service}.py`,
`backend/app/services/risk_engine/engine.py`,
`backend/app/services/streaming/{nlp_consumer,event_consumer,risk_consumer}.py`,
`backend/app/models/{__init__,cop}.py`, `backend/app/main.py`,
`backend/.env.example`,
`frontend/src/{App.tsx,utils/api.ts,pages/CopResourcePage.tsx,pages/ResourcesPage.tsx,pages/TasksPage.tsx,components/cop/FileUpload.tsx,components/cop/CopMap.tsx}`.

> Nota: ejecutar pytest/importar la app reescribe
> `backend/app/data/classifier_model.pkl` y `.sha256`. Se restauraron con
> `git checkout --` antes de cada commit y **no** forman parte de los cambios.

**No se hizo `push` de la rama.**

---

## 14. Cómo levantar el entorno (estado verificado)

Infraestructura en Docker y aplicación en local (útil cuando el build de la
imagen del backend es lento por red):

```bash
# 1) Infraestructura (db, redis, zookeeper, kafka)
docker compose up -d redis zookeeper kafka
# (la DB osint_db puede estar ya arriba; `docker compose up -d` levanta todo lo demás)

# 2) Backend (puerto 8001 para coincidir con el proxy de Vite)
cd backend
./venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8001

# 3) Frontend (puerto 3000)
cd frontend
npm run dev -- --host 0.0.0.0
```

- `backend/.env` apunta a `localhost:5433` (DB), `localhost:9092` (Kafka) y
  `localhost:6379` (Redis), por lo que funciona con la infra en Docker.
- Accesos: frontend en `http://localhost:3000`, backend en
  `http://localhost:8001`, health en `http://localhost:8001/health`.
- Login por defecto (según `backend/.env`): `admin` / `OsintIntel2026!`.

**Notas del entorno**
- Alternativa Docker completa: `docker compose up -d` construye las imágenes
  (backend instala `torch`/`sentence-transformers` y descarga el modelo spaCy).
  En redes lentas ese build puede tardar horas; por eso se recomienda el modo
  local con la infra en Docker.
- **WebSocket en dev**: el proxy de Vite (`vite.config.ts`) sólo reenvía `/api`.
  El frontend abre el WS en `/c2/ws`, que **no** queda proxeado; para alertas en
  vivo en desarrollo hay que añadir un proxy `'/c2'` en `vite.config.ts` o usar
  el despliegue Docker (mismo host para frontend y WS).
- Los flags nuevos están apagados por defecto; el backend registra en el arranque
  "Streaming pipeline started", "Auto-ingestion disabled via INGESTION_ENABLED=False"
  y "External bridge disabled via EXTERNAL_BRIDGE_ENABLED=False".
- `test_integration.py` requiere una base de pruebas `osint_db_test` separada
  (nunca la principal).
