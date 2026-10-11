# INFORME TÉCNICO EXHAUSTIVO — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel — Plataforma de Inteligencia de Fuentes Abiertas para Perú |
| **Versión documental de referencia** | 1.2.0 (`INFORME_TECNICO.md`, Octubre 2026) |
| **Repositorio auditado** | `/home/mr-daemon/osint-intel` |
| **Rama / commit** | `main` @ `61bafcc` (árbol de trabajo con cambios sin commitear) |
| **Fecha de auditoría** | 09 de octubre de 2026 |
| **Tipo de documento** | Informe técnico descriptivo basado en evidencia de código |
| **Estado global verificado** | Prototipo avanzado / NO apto para producción (ver documento de auditoría) |

> Este documento describe **el sistema realmente observado en el código**. Cada afirmación relevante se clasifica con uno de estos estados:
> **VERIFICADA FUNCIONAL · IMPLEMENTADA NO PROBADA · PARCIAL · SIMULADA/MOCK · ROTA · NO IMPLEMENTADA · NO VERIFICADA**.
> No se describe como funcional nada que no haya sido respaldado por código, configuración, esquema o ejecución local segura.

---

## 1. Resumen ejecutivo

OSINT Intel es una aplicación monolítica de dos capas (FastAPI + React) cuyo objetivo es recolectar información de fuentes abiertas peruanas, procesarla con NLP, asignarle un riesgo, agruparla en incidentes y presentarla en un Centro de Operaciones (COP) con mapas e informes SITREP.

El inventario real es: **120 archivos Python / ~14.300 líneas** en `backend/app`, **30 routers** con **184 endpoints** declarados, **28 archivos de pruebas** (193 funciones `test_`), **4 migraciones Alembic**; **94 archivos TypeScript/TSX / ~12.800 líneas** en `frontend/src`, **10 servicios API** y **8 stores Zustand**.

La arquitectura **declarada** en `INFORME_TECNICO.md` es esencialmente correcta en cuanto a inventario y stack, pero hay diferencias importantes entre lo **declarado** y lo **operativo**:

- El **pipeline de eventos por Kafka está roto** en dos de sus tres consumidores (`nlp_consumer` lanza `KeyError`; `risk_consumer` asigna un `dict` a una columna `Float`). Por tanto, la ruta automática "fuente → evento → riesgo → alerta" no completa.
- **No existe generación con LLM**: el "RAG Agent" produce respuestas por plantilla (`generate_answer_from_context`), y además su recuperación pgvector está rota (no hay extensión `vector`, la columna `embedding` es `TEXT` y la SQL falla). El endpoint `/ai/query` devuelve HTTP 500.
- La **búsqueda semántica real** con `all-MiniLM-L6-v2` existe y persiste vectores como JSON, pero solo embebe el **título** de los eventos.
- El **modelo spaCy en español está instalado pero nunca se importa**: el NLP es 100% expresiones regulares y diccionarios.
- Las **fuentes externas** (Noticias, Militares, Bomberos, SUTRAN, Sismos, CNAT) llegan a la tabla `external_events`, que **ningún componente del pipeline central lee**. Solo entran al COP si un operador pulsa manualmente "Importar a COP".
- El motor de riesgo es un **modelo heurístico determinista** (no predictivo); la afirmación "21 señales" son 21 funciones, de las cuales 11 se ponderan en v1 y 14 en el agregado operativo (que es el que realmente se guarda), y 2 no se usan en ninguna puntuación.
- La **correlación** es una suma ponderada de similitud de embeddings (opcional), tiempo, espacio y solapamiento de palabras clave. La "detección de campañas" no está conectada a la API y mide coincidencia temporal/textual, no coordinación real.
- El **COP** (ciclo de vida de incidentes, recursos, tareas, timeline, snapshots, recomendaciones) es la parte más sólida y **real**, aunque las **geocercas son solo visuales** (no hay evaluación punto-en-polígono ni disparo de alertas).
- El endpoint **"Descargar PDF" del SITREP devuelve texto plano** (`text/plain`, `.txt`): no se genera PDF.
- Hay **graves problemas de autorización**: el módulo `SITREP` completo y `POST /c2/seed-risk-demo` son **anónimos**, `/files/*` tiene **IDOR** (sin verificación de propietario) y `/uploads` está montado sin autenticación.
- La **geolocalización es estimativa** (gazéter de centroides + interpolación lineal de kilómetros), con riesgo de **falsa precisión**; el dataset `activos_criticos_lima.tsv` carga 147 instituciones educativas etiquetadas como "base militar" con precisiones sub-métricas.

**Conclusión de alto nivel:** el sistema es un andamiaje amplio y parcialmente funcional (especialmente el COP y la capa de fuentes), pero varias capacidades centrales anunciadas (RAG generativo, party pipeline de eventos, alertas automáticas de geocercas) no funcionan o no existen, y su postura de seguridad y despliegue no alcanza un estándar productivo.

---

## 2. Objetivos y alcance

**Objetivo de este documento:** reconstruir y describir, con evidencia verificable, la arquitectura, componentes, modelos de datos, flujos y comportamiento del sistema tal como está implementado.

**Dentro del alcance:**
- Inventario real del repositorio y comparación con `INFORME_TECNICO.md`.
- Backend: routers, servicios, core, modelos, esquemas, seguridad, pipeline Kafka, caché.
- Frontend: rutas, stores, servicios, componentes y estados.
- Motores de riesgo y correlación, NLP/RAG/embeddings, COP/geo/SITREP.
- Infraestructura, CI/CD, pruebas y preparación de despliegue.

**Fuera del alcance:**
- Modificación del código.
- Pruebas destructivas, contra sistemas externos o con datos reales sensibles.
- Penetración ofensiva.
- Evaluación legal de cumplimiento normativo.

**Limitaciones del método (ver §4):** no fue posible ejecutar la suite de pruebas backend (falta `pytest` en el entorno) ni pruebas de navegador; el sistema no se levantó de forma completa. Las secciones que dependen de ejecución se marcan como **NO VERIFICADA**.

---

## 3. Metodología de inspección

1. **Inventario recursivo** con `find`/`ls`, excluyendo `node_modules`, `.venv`, `dist`, `__pycache__`.
2. **Lectura dirigida** de routers, servicios, `core/`, modelos, migraciones, pruebas, `docker-compose*.yml`, Dockerfiles y workflows.
3. **Verificación por ejecución segura local** de fragmentos de lógica (p. ej. `nlp_service.analyze(...).keys()`, `calculate_risk(...)`, inspección del esquema PostgreSQL `:5433` y de `pg_extension`).
4. **Búsqueda de patrones** (`grep`) para probar/refutar afirmaciones: pgvector, LLM, geofence engine, `alert_on_entry`, `ai/query`, etc.
5. **Contraste** de cada afirmación de `INFORME_TECNICO.md` con el código.
6. **Comandos no destructivos** de infraestructura: `docker compose config`, `npx tsc --noEmit`, `npm run build`, `npm run lint`.

No se instalaron dependencias ni se ejecutaron migraciones. El único cambio accidental (un informe temporal en disco) fue revertido; el árbol de trabajo quedó en su estado previo.

---

## 4. Inventario del repositorio

### 4.1 Estructura de primer nivel

```
osint-intel/
├── backend/            # FastAPI + SQLAlchemy
│   ├── app/            # 120 archivos .py, ~14.322 líneas
│   │   ├── core/       # config, auth, rate limiter, cached, redis, kafka, metrics, logging, ws_auth
│   │   ├── routes/     # 30 routers, 184 endpoints @router.*
│   │   ├── services/   # 28 módulos + subpaquetes risk/, risk_engine/, correlation/, streaming/
│   │   ├── models/     # 10 módulos ORM
│   │   ├── schemas/    # 9 módulos Pydantic
│   │   ├── db/         # init_db, seed_data
│   │   └── utils/      # coords, text_cleaner, vector_utils, time_utils, content_hash
│   ├── migrations/     # alembic (4 versiones) + 001_*.sql manual
│   ├── scripts/        # preseed_tiles.py, import_critical_assets.py
│   ├── data/           # activos_criticos_lima.tsv
│   ├── tests/          # 28 archivos, 193 funciones test_
│   ├── migrate.py      # migrador standalone (fuera de Alembic)
│   └── Dockerfile
├── frontend/           # React 19 + TS + Vite + Tailwind + Leaflet
│   ├── src/            # 94 archivos .ts/.tsx, ~12.786 líneas
│   │   ├── services/   # 10 clientes API
│   │   ├── store/      # 8 stores Zustand
│   │   ├── pages/      # 6 (incl. CRUD genérico)
│   │   ├── components/ # pages/ (12), cop/, map/, header/, sidebar/, ui/
│   │   ├── types/
│   │   └── config/     # basemaps.ts
│   ├── Dockerfile / Dockerfile.dev
├── docs/               # 15 docs FASE_* + docs/audit/ (22 informes)
├── scripts/            # backup.sh, restore.sh
├── .github/workflows/  # ci.yml
├── docker-compose.yml / docker-compose.override.yml
├── run.sh
└── *.md                # README, INFORME_TECNICO, QA_AUDIT_REPORT, PRUEBAS, etc.
```

### 4.2 Diferencias entre `INFORME_TECNICO.md` y el código observado

| Afirmación del informe | Realidad verificada | Estado |
|---|---|---|
| "21 señales (riesgo) ponderadas" | 21 funciones; 11 ponderadas en v1, 14 en el agregado operativo (el que se guarda); 2 sin uso | PARCIAL/ENGAÑOSO |
| "RAG Agent" con recuperación pgvector | No hay LLM; pgvector no existe como extensión; columna `Text`; endpoint 500 | ROTO/MOCK |
| "Modelos: spaCy es_core_news_sm" | Instalado pero **nunca importado**; NLP regex/diccionario | NO IMPLEMENTADA |
| "Mapas base conmutables, proxy de tiles" | Implementado y coherente | VERIFICADA (estático) |
| "Soft delete + CRUD COP v1.2" | Implementado en código; migraciones Alembic **nunca se ejecutan** | PARCIAL |
| "WebSocket en tiempo real" | Handshake autenticado real; broadcast compartido | PARCIAL |
| "Basemaps 4 / endpoints tile" | Correcto | VERIFICADA |
| "Fuentes externas integradas al pipeline" | Solo escriben `external_events`; no alcanzan Event/riesgo/alertas | NO IMPLEMENTADA |
| "PDF SITREP" | `text/plain`, `.txt` | ROTO |
| "Caché Redis anti-estampida" | Existe en `cached_json`; el decorador `@cached` no lo usa | PARCIAL |

---

## 5. Arquitectura general verificada

El sistema es un **monolito de dos procesos** (backend FastAPI y frontend SPA) más cuatro servicios de infraestructura (PostgreSQL, Redis, Zookeeper, Kafka). No hay separación en microservicios. La comunicación es REST/JSON + WebSocket; el procesamiento asíncrono se intenta vía Kafka con tres consumidores en hilos daemon.

```mermaid
flowchart TB
    subgraph FE["Frontend SPA (React 19 / Vite)"]
        Router["React Router 7 (20 rutas)"]
        Stores["8 stores Zustand"]
        Svc["10 servicios API (apiFetch + JWT)"]
        WS["useWebSocketStore"]
    end

    subgraph BE["Backend FastAPI (Python 3.12)"]
        MW["Middleware: CORS, GZip, rate-limit, security headers, metrics, request-id"]
        Routes["30 routers / 184 endpoints"]
        Services["28 servicios + subpaquetes"]
        Core["core: auth, config, redis_cache, rate_limiter, kafka_*"]
        ORM["SQLAlchemy ORM (10 modelos)"]
    end

    subgraph INFRA["Infraestructura"]
        PG[("PostgreSQL 15 :5433")]
        RD[("Redis 7 :6379")]
        KF["Kafka 7.5 :9092 (topics raw-items, nlp-results, event-results, risk-results, alerts)"]
    end

    Router --> Svc --> MW --> Routes --> Services --> ORM --> PG
    Services --> RD
    Services --> KF
    WS <-->|/c2/ws, /ws| BE
    KF --> Cons["Consumidores: nlp_consumer, event_consumer, risk_consumer"]
    Cons --> Services
```

### 5.1 Evaluación arquitectónica

- **Separación de responsabilidades:** buena a nivel de carpetas (routes/services/core/models/schemas). Sin embargo, hay **duplicación de lógica de negocio** en los motores de riesgo/correlación (`risk/` vs `risk_engine/`; `correlation_engine.py` vs `correlation_engine_v2.py` vs `correlation/`).
- **Acoplamiento:** los routers llaman directamente a funciones de servicio (aceptable); los consumidores Kafka crean sesiones de BD propias y duplican el cálculo de riesgo.
- **Cohesión:** alta en `cop_service.py` (concentra gran parte del COP); baja en el subsistema de riesgo (4 módulos que implementan variantes).
- **Manejo de errores:** heterogéneo. Existen `try/except` que **tragan** excepciones y devuelven `[]`/`false` (frontend y servicios externos), y otros que **exponen `str(e)`** al cliente (backend).
- **Configuración:** centralizada en `core/config.py` (Pydantic Settings), pero con parámetros **muertos** (`SPACY_MODEL`, `EMBEDDING_MODEL`, `EMBEDDING_SIMILARITY_THRESHOLD` nunca leídos).
- **Persistencia:** SQLAlchemy 2.x, pool `pool_size=10, max_overflow=20, pool_pre_ping=True`; sin `pool_recycle` ni `pool_timeout`.
- **Escalabilidad:** limitada por réplica de factor 1 en Kafka, ausencia de políticas de reinicio, métricas en memoria y caché de tiles en disco local.
- **Observabilidad:** log estructurado con request-id (real); **sin** Prometheus/Grafana/OpenTelemetry; métricas en memoria reseteables.
- **Despliegue:** `create_all` en startup + Alembic no invocado + `migrate.py` standalone = **tres autoridades de esquema** en conflicto.

---

## 6. Stack tecnológico y dependencias

### 6.1 Backend

| Tecnología | Versión | Uso |
|---|---|---|
| Python | 3.12 | Runtime |
| FastAPI / Uvicorn | (requirements) | API ASGI |
| SQLAlchemy | 2.x | ORM |
| Pydantic / pydantic-settings | 2.x | Schemas / config |
| Alembic | 1.13+ | Migraciones (no invocadas) |
| PostgreSQL | 15 | BD principal |
| Redis | 7 | Rate limit, caché, colas |
| Kafka (confluent) | 7.5.0 | Pipeline asíncrono |
| sentence-transformers | (requirements) | Embeddings `all-MiniLM-L6-v2` |
| spaCy + es_core_news_sm | 3.8 | **Instalado, no importado** |
| scikit-learn | (requirements) | Clasificador opcional (solo si se entrena) |
| BeautifulSoup4 / feedparser / httpx / requests | varias | Scraping y feeds |
| PyJWT (python-jose) / bcrypt | varias | Auth |
| pgvector (python) | requirements | **Declarado, nunca importado** |

`requirements.txt` usa **únicamente cotas inferiores `>=` y no hay lockfile**, lo que impide reproducibilidad exacta.

### 6.2 Frontend

| Tecnología | Versión | Uso |
|---|---|---|
| React | 19.2.5 | UI |
| TypeScript | ~5.9 | Tipado |
| Vite | 8.0 | Build |
| React Router | 7.18 | Enrutado SPA (`lazy`+`Suspense`) |
| Tailwind CSS | 4.2 | Estilos |
| Leaflet / react-leaflet | 1.9.4 / 5.0 | Mapas |
| leaflet.heat | 0.2.0 | Heatmap |
| Recharts | 3.8 | Gráficos |
| Zustand | 5.0 | Estado |
| Framer Motion / Lucide | varias | Animaciones/iconos |

---

## 7. Backend: componentes y funcionamiento

### 7.1 Core

- **`main.py`:** registra middlewares (CORS, GZip, rate-limit, seguridad, métricas, request-id), monta `/uploads` (sin auth), define 2 WebSockets (`/ws`, `/c2/ws`), arranca el pipeline Kafka en `lifespan`, programa la ingesta según `INGESTION_ENABLED`, y ejecuta `Base.metadata.create_all` + `CREATE EXTENSION IF NOT EXISTS vector` (éxito silenciado por `try/except`).
- **`config.py`:** `Settings` Pydantic; `validate_production()` **solo actúa si `ENV=production`** y aborta el arranque ante `JWT_SECRET` vacío, `CORS_ORIGINS="*"` o credenciales admin ausentes.
- **`auth.py`:** bcrypt para contraseñas; JWT HS256 (access 24 h, refresh 168 h); `get_current_user` valida el token pero **no verifica el campo `type`**; `require_role` con jerarquía admin(3)>analyst(2)>viewer(1) aplicado solo a `/users`, `/audit`, `/admin`; si `API_KEY` está configurada, `X-API-Key` concede rol **admin** (funcionalidad latente).
- **`rate_limiter.py`:** ventana deslizante en Redis con fallback en memoria; reglas por endpoint (login 5/60s, register 2/600s, login_failed 3/900s, ingest 5/60s, default 60/60s); `/tiles/*` exento. **Si Redis falla, permite todo (fail-open)** y el `InMemoryRateLimiter` resulta inalcanzable por cómo `_get_limiter()` evalúa el cliente.
- **`redis_cache.py` / `cached.py`:** caché JSON con **lock anti-estampida** en `cached_json` (SET NX). El decorador `@cached` **no** usa lock y carece de timeouts de socket.
- **`kafka_producer.py` / `kafka_consumer.py`:** productor singleton perezoso, `acks=all`, `retries=3`, **sin idempotencia** y con `flush()` síncrono por mensaje; consumidor con `enable_auto_commit=True` y grupo único `osint-intel-pipeline`.
- **`ws_auth.py`:** valida el JWT recibido como **query param** (`?token=`), cierra 4001/4003 según rol.
- **`metrics.py` / `logging_config.py`:** contadores en memoria (máx 1000 muestras) y logging JSON/plain con request-id.

### 7.2 Superficie de endpoints (resumen)

184 endpoints declarados en 30 routers. Inventario por módulo y autenticación:

| Grupo de routers | Auth | Observación |
|---|---|---|
| `/auth`, `/users`, `/audit`, `/admin` | JWT / roles | Los únicos con `require_role` |
| `/events`, `/alerts`, `/kpis`, `/activity`, `/entities`, `/event-types`, `/sources`, `/raw-items`, `/ml`, `/nlp`, `/files`, `/ai`, `/c2` (cop + c2_enhanced) | JWT (cualquier rol) | Escritura sin distinción de rol |
| `/sitrep`, `/c2/risk/*`, `/c2/seed-risk-demo` | **ninguna** | Superficie anónima |
| `/datacrim`, `/bomberos`, `/sutran`, `/sismos`, `/cnat`, `/noticias`, `/militares`, `/dashboard`, `/mapa`, `/tiles`, `/health` | **ninguna** | Lectura pública |
| `WS /ws`, `WS /c2/ws` | JWT por query | Canal broadcast compartido |

Detalle funcional por dominio en las secciones siguientes. Referencias representativas: `routes/auth.py`, `routes/cop.py`, `routes/c2_enhanced.py`, `routes/sitrep.py`, `routes/files.py`, `routes/raw_items.py`.

### 7.3 Modelos de datos (SQLAlchemy)

10 módulos ORM. Entidades principales:

| Módulo | Tablas / entidades destacadas |
|---|---|
| `event.py` | `events` — `risk_score` (Float 0–1), `risk_level`, `embedding` (**Text**), `mentions_count`, `source_diversity`, `is_spike`, índices `idx_events_*` |
| `alert.py` | `alerts` — `deleted_at` |
| `cop.py` | `cop_incidents`, `cop_incident_updates/sources/evidence`, `cop_own_units`, `cop_critical_assets`, `cop_operational_tasks`, `cop_decision_recommendations`, `cop_route_impacts`, `cop_geofences`, `cop_operational_layers`, `cop_layer_items`, `cop_snapshots` — varias con `deleted_at` |
| `c2_graph.py` | `c2_entities`, `c2_entity_mentions`, `c2_relationship_edges`, `c2_correlation_groups` (con `deleted_at`), recursos C2 |
| `sitrep.py` | `situation_reports`, watchlists, alert rules, actions |
| `external_event.py` | `external_events` — datos de fuentes externas (sin lectores en el pipeline) |
| `raw_item.py`, `file.py`, `user.py`, `audit_log.py` | Ingesta cruda, archivos subidos, usuarios, auditoría |

Relaciones: cascadas `CASCADE` en hijos de incidente/entidad/evento; `uploaded_files` usa `SET NULL`. Los borrados lógicos (`deleted_at`) se aplican **manualmente** en las consultas (no hay filtro global).

---

## 8. Frontend: componentes y navegación

### 8.1 Rutas (React Router 7)

`App.tsx` registra 20 rutas con `lazy`+`Suspense` y `ProtectedRoute`: `/`, `/cop`, `/risk`, `/sitrep`, `/resources`, `/tasks`, `/route-impacts`, `/alerts`, `/recommendations`, `/correlation-groups`, `/mapadelito` (default), `/bomberos`, `/sutran`, `/sismos`, `/noticias`, `/militares`, `/config`, `/users`, `/audit`, `/profile`; catch-all a `/mapadelito`.

### 8.2 Estado (Zustand) y servicios

8 stores: `useAuthStore` (persistencia en **localStorage**), `useCopStore`, `useDelitoStore`, `useResourceStore`, `useRiskStore`, `useSitrepStore`, `useStore`, `useWebSocketStore` (reconexión automática). 10 servicios API con `apiFetch` (base `/api`, timeout 30 s, 401→refresh+retry): `c2`, `copCrud`, `datacrim`, `files`, `importToCop`, `layerData`, `resources`, `risk`, `sitrep`, `tasks`.

### 8.3 Páginas y componentes

- **COP** (`components/pages/CopPage.tsx` + `components/cop/*`): mapa Leaflet con capas dinámicas (`LayerRenderer`), panel de detalle/riesgo/decisiones/correlación, `ResizeHandle`, `LayerAdminPanel`/`LayerItemsManager` (CRUD real de capas), `LiveAlertToast`, `CriticalAssetManager`.
- **Fuentes**: `BomberosPage`, `SutranPage`, `SismosCnatUnificadoPage`, `NoticiasPage`, `MilitaresPage`, `DelitoUnificadoPage` (mapa de calor).
- **Admin**: `UsersPage`, `AuditPage`, `ProfilePage`.
- **Config**: `ConfigPage` — **decorativa** (ver auditoría).
- **v1.2**: `CopResourcePage` + `CopResourcePages` (CRUD genérico de impactos/alertas/recomendaciones/correlación).
- **Mapas base**: `config/basemaps.ts`, `components/map/BaseTiles.tsx`, `BasemapSwitcher.tsx`, `FitBoundsOnce.tsx`, `mapPerf.ts` — implementación coherente con el proxy `/tiles/`.

### 8.4 Estados y manejo de errores (verificado)

- `layerData.service.ts` y `importToCop.ts` **tragan errores** (devuelven `[]`/`false`).
- `BomberosPage` destruye el dataset ante error; `SutranPage`/`MilitaresPage` conservan datos obsoletos; sin estado `error` visible.
- `useDelitoStore` calcula `error` pero `DelitoUnificadoPage` no lo renderiza.
- `useRiskStore` fija `components: {}` hardcodeado.
- No hay debounce/`AbortController` en las búsquedas de Noticias/Militares.
- `RiskAnalyticsPage` envía parámetros de correlación hardcodeados y no pasa `region`.

---

## 9. Modelos de datos y relaciones (detalle)

- **`events`**: creado por `event_engine.process_event`; `embedding` como `Text` (JSON de un vector de 384 dims). El riesgo almacenado (0–1) proviene del **agregado operativo** de 14 señales.
- **`incidents` (COP)**: riesgo en escala **0–100** (schema `ge=0, le=100`). La única conversión implícita 0–1→0–100 está en `correlation_engine_v2.py` (`max_risk * 100`).
- **`external_events`**: unicidad `(source, external_id)` con `content_hash`; **write-only** respecto al pipeline.
- **`uploaded_files`**: FK `uploaded_by_id`, `incident_id`, `event_id`, todas `SET NULL`; archivos servidos en `/uploads/{YYYY}/{MM}/{DD}/{uuid}.{ext}` (sin auth).
- **Drift de esquema:** `app/migrate.py` añade columnas a `cop_incidents` (p. ej. `duplicate_probability`, `escalation_probability`, `geom_geometry geometry(Point,4326)`) que **no existen en el modelo** `Incident` (que usa `geom = Text`).

---

## 10. Inventario de API y endpoints

- **184 endpoints** `@router.get/post/put/patch/delete` en 30 routers.
- Endpoints anónimos destacados: todo `/sitrep/*` (17), `/c2/risk/*`, `/c2/seed-risk-demo` (escritura), `/datacrim/*` (11), `/bomberos/*`, `/sutran/*`, `/sismos/*`, `/cnat/*`, `/noticias/*`, `/militares/*`, `/dashboard/resumen`, `/mapa/marcadores`, `/tiles/*`, `/health/*`.
- Contrato roto: `GET /events/{id}` devuelve **200 con cuerpo `null`** para un id inexistente (`routes/events.py:79-80`).
- Código muerto detectado: frontend `datacrim.service.ts:4` apunta a `/datacrim/stats`, que **no existe**.

---

## 11. Arquitectura de ingesta OSINT

Dos universos desacoplados (evidencia completa en el documento de auditoría, CASO I):

```mermaid
flowchart LR
    subgraph FUENTES["Fuentes reales"]
        GN["Google News (noticias)"]
        GM["Google News search (militares)"]
        BOM["Bomberos (scrape)"]
        SUT["SUTRAN (geodata)"]
        SIS["IGP (API)"]
        CNA["DHN/CNAT (scrape)"]
        DAT["INEI DataCrim (ArcGIS)"]
    end
    GN --> EE[(external_events)]
    GM --> EE
    BOM --> EE
    SUT --> EE
    SIS --> EE
    CNA --> EE
    DAT --> DATROUTE["/datacrim/* (sin persistir)"]
    EE -.-> PAGES["Páginas propias /noticias /militares /bomberos /sutran /sismos"]

    subgraph CENTRAL["Pipeline central (Kafka)"]
        RSS["12 RSS + RPP + scrapers + GoogleNews fork"] --> RAW[(raw-items)]
        RAW --> NLP["nlp_consumer"] --> EV["event_consumer → process_event"] --> RISK["riesgo + alerta"]
    end
    MAN["Botón manual 'Importar a COP'"] --> INC[(cop_incidents)]
    EV -. correlación .-> INC
    INC --> SITREP["SITREP"]
    EV -.-> SITREP
```

- **`external_event_service.upsert_event`** escribe `external_events`; **ningún** módulo del pipeline central (`event_engine`, `risk_engine`, `cop_service`, `sitrep_*`) lee esa tabla.
- El pipeline central solo se alimenta de `ingestion_service.ingest_real_to_kafka`, **desactivado** porque `INGESTION_ENABLED=false` en el `.env` desplegado; además NewsAPI/GNews tienen claves vacías.
- En consecuencia, lo que puebla `events`/`alerts`/`cop_incidents` en un entorno recién instalado es **datos demo/seed** salvo que un operador ejecute ingestas manuales.

---

## 12. Procesamiento NLP

- **`nlp_service.analyze`** devuelve: `summary, keywords, entities, peru_entities, impact, rumor, operational_priority`. Implementado por `geo_service` con **regex y diccionarios** (entidades Perú, impacto por fatalidades/heridos, rumor por indicadores léxicos, sentimiento por lexicón ±0.05).
- **spaCy `es_core_news_sm`** está instalado y funciona, pero **no se importa en ningún archivo de `app/`**; `SPACY_MODEL` es configuración muerta.
- **Contrato roto:** `streaming/nlp_consumer.py:32` accede a `nlp_result["language"]` y `:36` a `nlp_result["event_type"]`, claves que `analyze()` **no produce** → `KeyError` por mensaje; `nlp_results` nunca se publica.
- **Clasificación:** `event_classifier` combina puntuación por palabras clave y "zero-shot" por coseno contra prototipos; el modelo sklearn solo existe si se entrena en caliente (`/ml/train`); **no hay artefacto preentrenado**.
- **Detección de picos:** heurística de conteo (1 h vs promedio de 6 h), no estadística.

---

## 13. Embeddings y búsqueda semántica

- **Modelo:** `all-MiniLM-L6-v2` (monolingüe, orientado a inglés), 384 dimensiones, cargado en CPU con `lru_cache`. **VERIFICADO**: genera vectores reales.
- **Persistencia:** `event_engine` embebe **solo el título** y guarda `vector_to_json(...)` en `events.embedding` (`Text`). Verificado en BD: 17/17 eventos con embedding; los vectores coinciden con el embedding del título.
- **pgvector:** la extensión **no está instalada** (`pg_extension` solo `plpgsql`); no hay columna `vector` ni índice; el paquete `pgvector` no se importa; la SQL de `rag_service.py:76-79` (`embedding::vector <=> :embedding::vector`) falla por sintaxis y por tipo inexistente.
- **Similitud realmente ejecutable:** coseno en memoria con NumPy, usado por deduplicación (`event_engine`, umbral fijo 0.78) y correlación.
- **Riesgo:** `add_100_events.py` inserta vectores **aleatorios**, lo que corrompería la búsqueda semántica si se ejecuta.

---

## 14. Motor de riesgo

- **`risk_engine/signals.py`**: 21 funciones de señal (fórmulas deterministas: conteos, mapas de palabras clave, hora del día, bucket de distancias/tiempos).
- **Ponderación real:** `WEIGHTS_V1` = 11 señales (suma 1.0); `OPERATIONAL_COMPONENTS` = 14 señales agrupadas en 5 componentes (suma 1.0). La función devuelve `score_v1`, `score_operational` y `score = score_operational` — es decir, **el riesgo almacenado es el operativo**, no v1.
- **Señales no usadas:** `duplicate_probability` y `response_time` se calculan pero no se ponderan en ninguna vía.
- **V2** (`risk_engine_v2.py`): 10 señales, escala 0–100, matemáticamente coherente (suma 1.0, clamp 0–100), pero 5 de sus 10 señales cuentan filas globales de BD **sin filtro geográfico** (mismo resultado para cualquier incidente). `_duplicate_probability` calcula un hash y lo descarta.
- **Motores muertos:** `risk/engine.py` (`RiskEngine`, `RiskConfig`) solo lo usan las pruebas.
- **“Probabilidad”/“predicción”:** no hay modelo estadístico; son sumas aditivas por umbrales.

---

## 15. Motor de correlación

- **Señales** (`correlation/signals.py`): `semantic` (coseno de embeddings, 0 si falta), `temporal` (decaimiento lineal), `spatial` (haversine), `entities` (Jaccard), `narrative` (Jaccard de tokens), `source`, `event_type` (igualdad), `infrastructure`, `route` (Jaccard sobre listas fijas).
- **Combinación** (`correlation/engine.py`): v1 = suma ponderada con compuertas (`threshold_gated`, techo 0.65 sin embedding); v2 = suma ponderada pura. Umbral de cluster 0.45; duplicados por hash de texto o coseno ≥0.85.
- **“Detección de campañas”** (`detect_campaigns`): puntuación por densidad temporal + concentración de fuentes + similitud textual; **no está conectada a la API** (el endpoint `/c2/campaigns` lee filas `CampaignDetectionResult` que solo crean los seeds). No modela actores ni coordinación real.
- **Path vivo:** `correlation_engine_v2` vía `/c2/correlation/run` y `/c2/correlation/groups`; el score del grupo se calcula entre el primer y último evento del clúster (estadístico débil). `correlation_engine.py` (v1) solo lo usan pruebas.

---

## 16. Gestión de incidentes COP

**VERIFICADA (código):** `cop_service.py` implementa ciclo de vida completo: crear (`nuevo`), confirmar (`confirmado`), descartar (`descartado`), cerrar (`cerrado`), actualizar (registra `IncidentUpdate`), borrado lógico (`deleted_at`), restaurar y listar eliminados. KPIs reales (`get_cop_kpis`), timeline (`IncidentUpdate`), snapshots (`CopSnapshot`) y broadcast WebSocket. **Recomendaciones** por reglas: 9 tipos de incidente definidos en `INCIDENT_TYPE_RECOMMENDATIONS`, generadas al crear el incidente.

**Geocercas: PARCIAL/ROTA.** CRUD completo y banderas `alert_on_entry`/`alert_on_exit`, pero **no existe** evaluación punto-en-polígono ni disparo de alertas al entrar/salir (cero coincidencias de `point_in_polygon`/`check_geofence`/`geofence_alert`). Son solo visuales.

---

## 17. Geolocalización y cartografía

- **Gazéter estático** `utils/coords.py` (~41 claves nombre→centroide) con `resolve_coords()`. Varias regiones y sus capitales comparten la misma coordenada (p. ej. La Libertad=Trujillo).
- **Extracción textual** de lat/lng explícitos y **interpolación lineal** por "km" en carreteras (`nlp_service._estimate_km_coordinates`, marcada `estimated: True`).
- **Asignación real en eventos:** gazéter (`event_engine`), no geocoding externo.
- **Falsa precisión:** tolerancia de 4–8 decimales; el dataset `activos_criticos_lima.tsv` usa precisiones sub-métricas y reutiliza coordenadas idénticas para instalaciones distintas.
- **Cartografía:** proxy de tiles `/tiles/` con whitelist de estilos, caché en disco (`.tilecache/`, TTL 30 días), `preseed_tiles.py`, y 4 basemaps conmutables en el frontend. Implementación real.

---

## 18. Gestión de recursos y tareas

`cop_service` gestiona unidades propias, activos críticos, tareas operacionales (con sincronización del estado de la unidad al crear/reasignar/completar) y recomendaciones, todas con borrado lógico/restauración. El CRUD de tareas migró de query params a body JSON. El frontend expone `ResourcesPage`, `TasksPage` y `CopResourcePage` (genérico).

**Calidad de datos:** la infraestructura es real y editable, pero el contenido depende de seeds demo (`seed_c2_data.py`, `seed_risk_demo.py`, `seed_full_data.py`) o de la importación del TSV. El TSV carga 147 registros etiquetados como "base militar" que en su mayoría son instituciones educativas.

---

## 19. Alertas, notificaciones y WebSocket

- **Alertas:** modelo `alerts`; `generate_alert_if_needed` (`risk_engine/engine.py`) crea una alerta **para toda severidad** (sin umbral) y hace broadcast.
- **Duplicación:** el pipeline central calcula riesgo y crea alertas en `process_event` y **otra vez** en `risk_consumer` (ver §22), con broadcasts WS duplicados.
- **WebSocket:** `/ws` y `/c2/ws`, autenticados por token en query, sin requerimiento de rol, canal broadcast compartido; `useWebSocketStore` reconecta automáticamente.
- **Cola de alertas en Redis:** `push_alert`/`pop_alerts`; consumida por `routes/raw_items.py`.

---

## 20. Generación de SITREP

- **Contenido:** `sitrep_service` y `sitrep_enhanced` derivan el informe de `Incident`, `Event` y `RouteImpact` reales de la BD (distribución de riesgo, top de eventos, regiones). Con BD vacía produce un informe vacío/cero; **no inventa hechos**.
- **Exportación:** `GET /sitrep/reports/{id}/text` devuelve texto; `GET .../pdf` devuelve **`PlainTextResponse`** con `Content-Disposition: attachment; filename="sitrep_{id}.txt"` y `generate_pdf_text` retorna `report.summary`. **No hay PDF real** ni librería de PDF.
- **Auth:** el router SITREP no exige autenticación a nivel de router (solo `/generate`).

---

## 21. Sistema RAG e integración LLM

- **No hay LLM.** `generate_answer_from_context` (`rag_service.py:266`) declara en su docstring "without external LLM" y añade al final "configure un proveedor LLM". Es una **plantilla** que resume conteos de secciones.
- **Bug de formato:** comprueba `"[CRITO]"` mientras el contexto se formatea como `"[CRITICO]"`, por lo que nunca marca eventos críticos.
- **Recuperación rota:** la SQL pgvector falla; el `except` llama al fallback **sin `rollback()`**, arrastrando la transacción abortada → error `InFailedSqlTransaction`. Resultado: `/ai/query` responde **HTTP 500**.
- **UI:** no hay ningún componente frontend que consuma `/ai/query` ni `/ai/suggestions`.

---

## 22. Kafka y procesamiento asíncrono

Topics (`kafka_config.py`): `raw-items`, `nlp-results`, `event-results`, `risk-results`, `alerts`. Productor singleton sin idempotencia; consumidores con auto-commit y grupo único.

```mermaid
flowchart LR
    ING["ingest_real_to_kafka (INGESTION_ENABLED=false)"] --> RAW["raw-items"]
    RAW --> NLP["nlp_consumer"]
    NLP -->|"X KeyError language/event_type"| NRES["nlp-results (nunca producido)"]
    NRES --> EV["event_consumer → process_event (riesgo + alerta)"]
    EV --> ERES["event-results"]
    ERES --> RISK["risk_consumer"]
    RISK -->|"X dict→Float, TypeError"| RRES["risk-results (sin consumidor)"]
    RISK -->|"alerts"| AL["alerts (sin consumidor Kafka)"]
```

**Hallazgos verificados:** `nlp_consumer` lanza `KeyError` (líneas 32 y 36); `risk_consumer` asigna el `dict` de `calculate_risk` a `Event.risk_score` (Float) y lo pasa a `classify_risk` (`dict < 0.3` → `TypeError`) en líneas 39-42; el riesgo se calcula ≥3 veces y se crean hasta 2 alertas por evento; auto-commit puede perder mensajes; no hay DLQ; los consumidores se recrean cada ~1 s por `consumer_timeout_ms=1000`.

---

## 23. Redis y estrategias de caché

- **Uso:** rate limiting, caché de datos externos (`ext:*`, TTL 300 s), caché de endpoints (`@cached`), estado de pipeline, cola de alertas, contadores de métricas.
- **Anti-estampida:** implementado en `cached_json`; **ausente** en el decorador `@cached`.
- **Degradación:** la caché degrada con elegancia (retorna `None`/`[]`); el **rate limiting falla en abierto** (permite todo sin Redis).
- **TTL:** `event_state` 24 h, `risk_score` 12 h; `alert_queue`/`recent_events`/`entity_graph` sin TTL.

---

## 24. Seguridad y control de acceso

Resumen (detalle y severidades en el documento de auditoría):

- **JWT** HS256; access 24 h, refresh 168 h; `get_current_user` no valida `type` (un refresh sirve como access); `/auth/refresh` usa `settings.JWT_SECRET` directo (rompe si el secreto se autogenera).
- **Registro** fuerza `role="viewer"` (`routes/auth.py:32`) — correcto.
- **Autorización gruesa:** destrucción de incidentes/recursos/tareas/recomendaciones/geocercas y `/ml/train` accesibles a cualquier token (incluido `viewer`).
- **IDOR en `/files`**: sin filtro por `uploaded_by_id`; `GET /files` lista todo; descarga/borrado por id sin verificación; `/uploads` montado sin auth.
- **Endpoints anónimos de escritura:** `/sitrep/*`, `/c2/seed-risk-demo`, `/c2/risk/evaluate/*`.
- **CORS `*` + credenciales** en dev; bloqueado en producción solo si `ENV=production`.
- **Fuga de detalles:** `str(e)` en `HTTPException` (health, c2_enhanced, cop); sin manejador global de excepciones.
- **Secretos:** `.env` excluido de git (verificado); `run.sh` genera `.env` con CORS `*` y credenciales admin por defecto.

---

## 25. Docker e infraestructura

- **Servicios** (`docker-compose.yml`): `db` (postgres:15, healthcheck, `restart: always`), `redis:7` (sin volumen ni restart), `zookeeper` y `kafka` (sin volumen, sin healthcheck, sin restart, `replication_factor=1`), `backend` (build, healthcheck, `depends_on` db/redis healthy), `frontend` (nginx, sin healthcheck).
- **`docker-compose.override.yml`** se carga automáticamente → `docker compose up` levanta backend con `--reload`, bind mount del código, `ENV=development`, frontend `Dockerfile.dev`. **No existe `docker-compose.prod.yml`.**
- **`backend/Dockerfile`** no aplica migraciones; confía en `create_all`.
- **Versiones:** imágenes con tags mayores flotantes; `requirements.txt` sin lockfile.

---

## 26. CI/CD

`.github/workflows/ci.yml` con 5 jobs: `backend-lint`, `backend-test` (Postgres pgvector + Redis), `frontend-lint`, `docker-build` (needs test+lint), `integration-test` (needs test+lint, `docker compose up`).

**Verificado localmente:**
- `frontend-lint` **falla**: `npm run lint` → "43 problems (32 errors, 11 warnings)".
- `integration-test` **falla**: `docker-compose.yml` declara `env_file: ./backend/.env` no versionado → `docker compose config` aborta.
- `backend-test` **falla por diseño estático**: `test_e2e.py` requiere un servidor en `:8000` y el suite se ejecuta con `-x`.

No hay job de CD ni de despliegue/rollback.

---

## 27. Pruebas y resultados

- **Backend:** 28 archivos, 193 funciones `test_` (3 async marcadas `skip` por falta de `pytest-asyncio`). Mayoría unitarias con `MagicMock`/overrides; `test_integration.py` requiere PostgreSQL real; `test_e2e.py` requiere servidor vivo; `test_embedding_service.py`/`test_rag_service.py` cargan el modelo real.
- **Ejecución local:** **no posible** — ni `python` global ni el venv tienen `pytest`; `ruff`/`mypy` tampoco. No se instalaron.
- **Frontend:** **0 archivos de prueba**, sin framework ni script `test`.
- **Build/typecheck frontend:** `npx tsc --noEmit` OK; `npm run build` OK; `npm run lint` falla (32 errores).

La existencia de pruebas no acredita su éxito; la cobertura efectiva es **NO VERIFICADA**.

---

## 28. Flujos completos de datos

### 28.1 Flujo "real" esperado (roto)

```
Fuente externa → ingest_real_to_kafka (desactivado) → Kafka raw-items → nlp_consumer (ROTO) →
nlp-results → event_consumer → process_event (riesgo+alerta) → event-results →
risk_consumer (ROTO) → alerts
```

### 28.2 Flujo operado realmente hoy

```
Operador → páginas de fuente → POST /c2/incidents (manual) → cop_incidents → SITREP
Seed demo (POST /c2/seed-risk-demo, /raw-items/ingest-demo) → events/incidents/alerts demo
```

### 28.3 Flujo de fuentes externas

```
Fuente → route → upsert_event → external_events → (fallback de su propia página). Fin.
```

---

## 29. Matriz de funcionalidades verificadas

| ID | Capacidad | Estado |
|---|---|---|
| F-01 | Login JWT + brute-force + refresh | PARCIAL (refresh frágil, sin validación de `type`) |
| F-02 | Registro con rol forzado a viewer | VERIFICADA (código) |
| F-03 | COP ciclo de vida de incidentes | VERIFICADA (código) |
| F-04 | Recomendaciones por reglas (9 tipos) | VERIFICADA (código) |
| F-05 | Timeline / snapshots COP | VERIFICADA (código) |
| F-06 | Geocercas con alertas enter/exit | NO IMPLEMENTADA (solo visual) |
| F-07 | Soft delete / restore COP | PARCIAL (código sí; migraciones no aplicadas) |
| F-08 | CRUD recursos/tareas | VERIFICADA (código) |
| F-09 | Fuentes externas (6) a `external_events` | PARCIAL (real API, aislada) |
| F-10 | Integración externa → Event/riesgo/alertas | NO IMPLEMENTADA |
| F-11 | Pipeline Kafka end-to-end | ROTA |
| F-12 | Motor de riesgo | IMPLEMENTADA NO PROBADA (heurístico) |
| F-13 | Correlación | IMPLEMENTADA NO PROBADA (heurística) |
| F-14 | Detección de campañas | NO IMPLEMENTADA en API (solo seed) |
| F-15 | Embeddings MiniLM | VERIFICADA (título) |
| F-16 | Búsqueda semántica pgvector | ROTA |
| F-17 | RAG generativo / LLM | NO IMPLEMENTADA (plantilla) + endpoint 500 |
| F-18 | NLP spaCy | NO IMPLEMENTADA (regex) |
| F-19 | SITREP contenido | VERIFICADA (derivado de BD) |
| F-20 | SITREP export PDF | ROTA (texto plano) |
| F-21 | Proxy de tiles + caché | VERIFICADA |
| F-22 | Basemaps conmutables | VERIFICADA |
| F-23 | Caché anti-estampida | PARCIAL |
| F-24 | WebSocket tiempo real | PARCIAL |
| F-25 | Autorización por rol robusta | NO IMPLEMENTADA |
| F-26 | ConfigPage funcional | MOCK |
| F-27 | Monitoreo (Prometheus/Grafana) | NO IMPLEMENTADA |
| F-28 | Migraciones automáticas | ROTA (workflow) |

---

## 30. Métricas reales del proyecto

| Métrica | Valor medido |
|---|---|
| Archivos Python (`backend/app`) | 120 |
| Líneas Python (`backend/app`) | 14.322 |
| Routers FastAPI | 30 |
| Endpoints declarados | 184 |
| Modelos ORM (módulos) | 10 |
| Módulos de servicio (top-level) | 28 (+ 4 subpaquetes) |
| Archivos de prueba backend | 28 |
| Funciones `test_` | 193 |
| Migraciones Alembic | 4 (+ 1 SQL manual + `migrate.py`) |
| Archivos TS/TSX (`frontend/src`) | 94 |
| Líneas TS/TSX (`frontend/src`) | 12.786 |
| Servicios API frontend | 10 |
| Stores Zustand | 8 |
| Rutas frontend | 20 |
| Archivos de prueba frontend | 0 |
| Cobertura de pruebas | NO VERIFICADA |

---

## 31. Conclusiones técnicas

El sistema tiene una base de ingeniería apreciable (estructura modular, COP funcional, capa de fuentes reales, proxy de tiles eficiente, logging con correlación y borrado lógico), pero la distancia entre lo **declarado** y lo **operativo** es grande y afecta a funciones centrales: el **pipeline de eventos Kafka está roto**, el **RAG no existe como capacidad generativa**, la **búsqueda semántica pgvector no funciona**, el **NLP no usa spaCy**, las **fuentes externas no se integran al loop de inteligencia** y **varias superficies de escritura son anónimas o sin control de rol**.

Ninguna de estas conclusiones debe leerse como "todo el sistema falla": el COP, la gestión de recursos, el SITREP (contenido) y la capa de datos externos funcionan, pero lo hacen **de forma aislada y con calidad de datos no verificada**.

---

## 32. Anexos y evidencias

### 32.1 Evidencias de código seleccionadas

| Hallazgo | Evidencia |
|---|---|
| No hay LLM; plantilla | `app/services/rag_service.py:266-303`, `:301` |
| SQL pgvector sobre columna `Text` | `app/services/rag_service.py:76,79`; `app/models/event.py:32` |
| Fallback sin rollback | `app/services/rag_service.py:103-105` |
| Bug `[CRITO]` vs `[CRITICO]` | `app/services/rag_service.py:281` |
| `nlp_consumer` KeyError | `app/services/streaming/nlp_consumer.py:32,36` |
| `risk_consumer` dict→Float | `app/services/streaming/risk_consumer.py:39-42` |
| SITREP PDF = texto plano | `app/routes/sitrep.py:50-62`; `app/services/sitrep_enhanced.py:214` |
| Riesgo almacenado = operativo | `app/services/risk_engine/engine.py:65-71`; `app/services/risk/aggregator.py` |
| Registro fuerza viewer | `app/routes/auth.py:32` |
| Initial migration sin DDL | `migrations/versions/71175197a3d9_initial_schema.py` (0 `create_table/add_column`) |
| `/events/{id}` null 200 | `app/routes/events.py:77-80` |
| `/uploads` sin auth | `app/main.py:206` |
| ConfigPage decorativa | `frontend/src/components/pages/ConfigPage.tsx` (sin `onClick` en acciones) |
| Sin UI de RAG | grep `/ai/query` en `frontend/src` = 0 coincidencias |

### 32.2 Pruebas no ejecutadas y su procedimiento

| Prueba | Motivo de no ejecución | Procedimiento para reproducir |
|---|---|---|
| Suite backend (`pytest`) | `pytest` no instalado en el entorno | `pip install -r requirements-dev.txt && pytest tests/ -v` |
| Ruff / Mypy | no instalados | `pip install ruff mypy && ruff check app/ && mypy app` |
| Tests de frontend | no existen | (requiere crear framework Vitest/RTL) |
| E2E navegador | sin Chromium | Playwright con navegadores instalados |
| Carga | no ejecutada | Locust según `docs/audit/12_TESTING_STRATEGY.md` |
| Validación con servicios reales | no autorizado / no destructivo | levantar stack y verificar endpoints `200` |

---

*Documento generado a partir de inspección estática, verificación local no destructiva y contraste con `INFORME_TECNICO.md`. Las secciones no verificadas se marcan explícitamente.*
