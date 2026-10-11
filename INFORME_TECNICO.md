# INFORME TÉCNICO — OSINT INTEL

> **Plataforma de Inteligencia de Fuentes Abiertas (OSINT)**  
> Monitoreo, análisis y gestión de incidentes en Perú  
> **Versión:** 1.2.0 | **Última actualización:** Octubre 2026

---

## ÍNDICE

1. [RESUMEN EJECUTIVO](#1-resumen-ejecutivo)
2. [ARQUITECTURA GENERAL](#2-arquitectura-general)
3. [STACK TECNOLÓGICO](#3-stack-tecnológico)
4. [BACKEND (Python/FastAPI)](#4-backend-pythonfastapi)
   - 4.1 Core e Infraestructura
   - 4.2 Modelos de Datos
   - 4.3 Esquemas Pydantic
   - 4.4 Rutas/Endpoints
   - 4.5 Servicios
   - 4.6 Pipeline de Streaming (Kafka)
   - 4.7 Motor de Riesgos
   - 4.8 Motor de Correlación
   - 4.9 Sistema COP (Common Operating Picture)
   - 4.10 Sistema SITREP
   - 4.11 Scrapers y Fuentes Externas
   - 4.12 RAG Agent (Retrieval-Augmented Generation)
   - 4.13 Borrado Lógico (Soft Delete) y CRUD de Recursos COP
   - 4.14 Proxy de Tiles y Basemaps de Mapas
   - 4.15 Utilidades
5. [FRONTEND (React/TypeScript)](#5-frontend-reacttypescript)
   - 5.1 Estructura General
   - 5.2 Gestión de Estado (Zustand)
   - 5.3 Servicios/APIs
   - 5.4 Componentes y Páginas
   - 5.5 Sistema COP - Componentes de Mapa
   - 5.6 Mapas Base, Rótulos y Rendimiento
6. [INFRAESTRUCTURA DOCKER](#6-infraestructura-docker)
7. [PIPELINE DE PROCESAMIENTO](#7-pipeline-de-procesamiento)
8. [SEGURIDAD Y AUTENTICACIÓN](#8-seguridad-y-autenticación)
9. [CI/CD Y DEVOPS](#9-cicd-y-devops)
10. [PRUEBAS](#10-pruebas)
11. [SCRIPTS DE UTILIDAD](#11-scripts-de-utilidad)
12. [DIAGRAMA DE ARQUITECTURA](#12-diagrama-de-arquitectura)
13. [MÉTRICAS DEL PROYECTO](#13-métricas-del-proyecto)
14. [MEJORAS v1.2](#14-mejoras-v12-octubre-2026)
15. [AUDITORÍA QA Y DEUDA TÉCNICA](#15-auditoría-qa-y-deuda-técnica)

---

## 1. RESUMEN EJECUTIVO

**OSINT Intel** es una plataforma integral de inteligencia de fuentes abiertas diseñada para el monitoreo, análisis y gestión de incidentes en Perú. Integra un pipeline completo de procesamiento de datos que abarca desde la ingesta de fuentes abiertas (RSS, APIs, scraping web) hasta la visualización en un centro de comando y control (COP) con mapas interactivos, paneles de riesgo y generación automatizada de informes situacionales (SITREP).

### Capacidades Principales

- **Ingesta multi-fuente**: RSS, NewsAPI, GNews, scraping web, datos mock
- **Procesamiento NLP**: Extracción de entidades peruanas, keywords, análisis de sentimiento, detección de rumores
- **Correlación de eventos**: Agrupación semántica, temporal, espacial y por entidades usando embeddings (384-d)
- **Motor de riesgos**: 21 señales ponderadas con puntuación compuesta y clasificación (bajo/medio/alto/crítico)
- **Detección de picos**: Algoritmo de ventana temporal para identificar anomalías en menciones
- **Pipeline de streaming**: Kafka con 3 consumidores (NLP, eventos, riesgos)
- **COP (Common Operating Picture)**: Gestión de incidentes, activos críticos, unidades propias, geocercas, rutas afectadas, capas operacionales
- **CRUD completo de recursos COP**: Interfaz unificada para impactos de ruta, alertas, recomendaciones y grupos de correlación
- **Borrado lógico (soft delete)**: Recursos COP, incidentes, activos, tareas, alertas y grupos de correlación son restaurables (no se pierde el historial auditable)
- **SITREP**: Generación automatizada de informes de situación con distribución de riesgo
- **RAG Agent**: Consultas en lenguaje natural sobre datos OSINT usando búsqueda semántica con pgvector
- **Mapas base conmutable**: Satélite, calles, topográfico y oscuro (Esri) con rótulos superpuestos y proxy de tiles con caché en disco
- **Caché de fuentes externas**: Redis (TTL 5 min) con lock anti-estampida para scrapers lentos (Bomberos, Sismos, SUTRAN, Noticias, Militares, CNAT)
- **Dashboard en tiempo real**: KPIs, mapas de calor, WebSockets, gráficos interactivos
- **Autenticación JWT**: Roles (admin/analyst/viewer), auditoría de acciones, brute-force protection
- **CI/CD**: Pipeline GitHub Actions con lint, test, build Docker e integration tests

---

## 2. ARQUITECTURA GENERAL

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React 19 + Vite)                    │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────┐ │
│  │  Auth   │ │   COP    │ │  Riesgo  │ │ SITREP   │ │Fuentes    │ │
│  │  Store  │ │  Store   │ │  Store   │ │  Store   │ │Externas   │ │
│  └────┬────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └─────┬─────┘ │
│       └───────────┴────────────┴────────────┴──────────────┘       │
│                           │ HTTP / WebSocket                        │
└───────────────────────────┼─────────────────────────────────────────┘
                            │
┌───────────────────────────┼─────────────────────────────────────────┐
│                    BACKEND (FastAPI - Python 3.12)                   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │  Routes  │ │ Services │ │  Core    │ │  Models  │ │ Schemas  │ │
│  │  (30)    │ │  (28)    │ │  (13)    │ │  (12)    │ │  (9)     │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ │
│       └────────────┴────────────┴────────────┴────────────┘       │
│                            │                                        │
│  ┌────────────────────────┴─────────────────────────────────────┐  │
│  │                    PIPELINE KAFKA                              │  │
│  │  raw-items → [NLP Consumer] → nlp-results → [Event Consumer] │  │
│  │  → event-results → [Risk Consumer] → risk-results → alerts   │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                            │                                        │
└───────────────────────────┼─────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────────────┐ ┌───────────────┐ ┌───────────────────┐
│  PostgreSQL 15 │ │   Redis 7    │ │   Kafka + ZK       │
│  + pgvector    │ │   Caché      │ │   Streaming        │
└───────────────┘ └───────────────┘ └───────────────────┘
```

---

## 3. STACK TECNOLÓGICO

### Backend (Python 3.12)

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| FastAPI | 0.110.0 | Framework REST API |
| SQLAlchemy | 2.0.25 | ORM |
| PostgreSQL 15 | - | Base de datos relacional |
| pgvector | - | Extension para embeddings |
| Apache Kafka | 7.5.0 | Pipeline de streaming |
| Redis | 7 | Caché y datos en tiempo real |
| spaCy | es_core_news_sm | NLP español |
| sentence-transformers | all-MiniLM-L6-v2 | Embeddings (384d) |
| scikit-learn | - | ML utilities |
| APScheduler | 3.10+ | Programación de tareas |
| Trafilatura | 1.6+ | Extracción de contenido web |
| bcrypt | 4.0+ | Hashing de contraseñas |
| python-jose | - | JWT |
| websockets | 10+ | Comunicación en tiempo real |
| uvicorn | 0.27.1 | Servidor ASGI |
| feedparser | - | Parsing de RSS |
| beautifulsoup4 | - | Scraping HTML |
| tenacity | 8.2+ | Reintentos |
| httpx | 0.27+ | Cliente HTTP (proxy de tiles, scrapers) |
| Alembic | 1.13+ | Migraciones de base de datos |
| Pillow | 10+ | Miniaturas de archivos |

### Frontend (TypeScript/React)

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| React | 19.2.5 | UI Framework |
| TypeScript | 5.9 | Tipado estático |
| Vite | 8.0+ | Build tool |
| React Router | 7.18 | Enrutamiento SPA |
| Tailwind CSS | 4.2.4 | Estilos |
| Leaflet | 1.9.4 | Mapas interactivos |
| react-leaflet | 5.0.0 | Integración React-Leaflet |
| leaflet.heat | 0.2.0 | Mapas de calor |
| Recharts | 3.8.1 | Gráficos |
| Zustand | 5.0.12 | State management |
| Framer Motion | 12.38+ | Animaciones |
| Lucide React | 1.14+ | Iconos |

### Infraestructura

| Servicio | Puerto | Propósito |
|----------|--------|-----------|
| PostgreSQL 15 | 5433 | Base de datos |
| Redis 7 | 6379 | Caché |
| Zookeeper 7.5.0 | 2181 | Coordinación Kafka |
| Kafka 7.5.0 | 9092/9093 | Streaming |
| Backend | 8001 | API REST |
| Frontend | 3000 | UI |

---

## 4. BACKEND (Python/FastAPI)

### 4.1 Core e Infraestructura

#### `app/core/config.py` — Configuración central
Clase `Settings` (pydantic-settings) con todas las variables de entorno:
- **DB**: `DATABASE_URL`
- **Kafka**: `KAFKA_BOOTSTRAP_SERVERS`
- **Redis**: `REDIS_URL`
- **JWT**: `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRATION_HOURS`
- **Modelos NLP**: `SPACY_MODEL`, `EMBEDDING_MODEL`
- **Umbrales de riesgo**: `RISK_THRESHOLD_LOW=0.3`, `MEDIUM=0.6`, `HIGH=0.8`
- **Detección de picos**: `SPIKE_WINDOW_HOURS=1`, `BASELINE_HOURS=6`, `THRESHOLD=0.6`
- **Pool DB**: `DB_POOL_SIZE=10`, `DB_MAX_OVERFLOW=20`
- **Rate limiting**: `RATE_LIMIT_ENABLED`
- **Admin**: `ADMIN_USERNAME`, `ADMIN_PASSWORD`

#### `app/core/database.py` — Conexión a base de datos
- `engine`: SQLAlchemy engine con pool de conexiones (`pool_pre_ping=True`)
- `SessionLocal`: sessionmaker para crear sesiones
- `Base`: declarative_base para modelos ORM
- `get_db()`: dependencia FastAPI para inyección de sesiones

#### `app/core/auth.py` — Autenticación y autorización
- **JWT**: Creación/validación de tokens (HS256), auto-generación de secret si no está configurado
- **bcrypt**: `hash_password()` y `verify_password()` con salts
- **Roles**: Jerarquía `admin=3 > analyst=2 > viewer=1`
- **`get_current_user()`**: Extrae usuario de token JWT o API Key
- **`require_role()`**: Decorator para proteger endpoints por rol
- **`log_audit()`**: Registro de acciones de auditoría en DB

#### `app/core/cached.py` — Cache Redis (Async-Aware, v1.1)
- Decorador `@cached(ttl=N)` para cachear respuestas de endpoints
- **Soporte async**: Detecta `inspect.iscoroutinefunction()` y genera async_wrapper o sync_wrapper
- Key generation: `cache:{module}:{qualname}:{args_hash}`
- Graceful degradation si Redis no está disponible

#### `app/core/kafka_config.py` — Configuración Kafka
- 5 topics: `raw-items`, `nlp-results`, `event-results`, `risk-results`, `alerts`
- 3 particiones por topic, factor de replicación 1
- Consumer group: `osint-intel-pipeline`

#### `app/core/kafka_producer.py` — Productor Kafka
- Singleton con reconexión cada 30s
- Serialización JSON
- `acks=all`, `retries=3`, `batch_size=16384`
- `flush_producer()` para limpieza graceful

#### `app/core/kafka_consumer.py` — Consumidor Kafka
- Deserialización JSON
- Reintentos configurables (3 intentos con 5s de delay)
- `auto_offset_reset=earliest`

#### `app/core/redis_cache.py` — Caché Redis
- Clase `RedisCache` con métodos:
  - `set/get_event_state()` — Estado de eventos con TTL
  - `set/get_risk_score()` — Scores de riesgo cacheados
  - `push/pop_alerts()` — Cola de alertas FIFO
  - `increment_metric()` — Contadores
  - `track_recent_event()` — Eventos recientes (máx 1000)
  - `update/get_entity_graph()` — Graph de entidades (sets)
  - `get_json()/set_json()` — Serialización JSON genérica (NUEVO v1.2)
  - `cached_json(key, ttl, producer, force=False)` — Cache-aside con **lock Redis `SET NX`** (NUEVO v1.2): evita que N peticiones concurrentes disparen N llamadas al upstream lento (anti-estampida / cache stampede)

#### `app/core/rate_limiter.py` — Rate Limiting con Brute-Force Protection
- Dual: Redis (si disponible) + InMemory fallback
- Algoritmo: sliding window por bloque de tiempo
- **Límites por endpoint**:
  - Login: 5/min por IP
  - Login failed: 3/15min por username+IP (brute-force protection)
  - Register: 2/10min por IP
  - Password change: 3/5min por IP
  - Ingest: 5/min por IP
  - Default: 60/min por IP
- `check_login_failed_limit()`: Bloquea tras 3 intentos fallidos (15min)
- `record_failure()`: Registra intento fallido para tracking
- **`EXEMPT_PREFIXES = ("/tiles/",)`** (NUEVO v1.2): el proxy de tiles queda exento del límite global (una vista de mapa pide 16-30 tiles; sin la exención devolvía 429 y los distritos aparecían en blanco)

#### `app/core/ws_auth.py` — Autenticación WebSocket (NUEVO v1.1)
- `authenticate_ws()`: Valida token JWT de query params + verifica roles
- Códigos de cierre: 4001 (token inválido), 4003 (permisos insuficientes)
- Retorna `WsUser` con id, username, role
- Used by `/ws` y `/c2/ws` endpoints

---

### 4.2 Modelos de Datos (SQLAlchemy ORM)

#### `Event` — Eventos Procesados (`events`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | Integer PK | Identificador único |
| `title` | String | Título del evento |
| `type` | String | Tipo (security, natural_disaster, social_event, etc.) |
| `summary` | Text | Resumen del evento |
| `location` | String | Ubicación |
| `region` | String | Región |
| `district` | String | Distrito |
| `risk_score` | Float | Puntuación de riesgo (0.0-1.0) |
| `risk_level` | String | Nivel (bajo/medio/alto/critico) |
| `mentions_count` | Integer | Número de menciones |
| `source_diversity` | Integer | Diversidad de fuentes |
| `spike_score` | Float | Score de pico |
| `is_spike` | Boolean | ¿Es un pico? |
| `embedding` | Text | Vector 384d en JSON |
| `lat/lng` | Float | Coordenadas geográficas |
| `created_at/updated_at` | DateTime | Timestamps |
| **Índices**: `type+risk_level`, `risk_level+updated_at`, `location+type`

#### `Alert` — Alertas de Riesgo (`alerts`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | Integer PK | |
| `event_id` | Integer FK | Evento relacionado |
| `severity` | String | medio/alto/critico |
| `message` | Text | Mensaje descriptivo |
| `risk_score` | Float | Score asociado |
| `status` | String | active/reviewed |
| `created_at/reviewed_at` | DateTime | |

#### `User` — Usuarios (`users`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | Integer PK | |
| `username` | String | Nombre de usuario (único) |
| `email` | String | Email |
| `hashed_password` | String | Hash bcrypt |
| `role` | String | admin/analyst/viewer |
| `is_active` | Boolean | |

#### `RawItem` — Items Crudos (`raw_items`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | Integer PK | |
| `title` | String | Título original |
| `content` | Text | Contenido completo |
| `source` | String | Fuente (RPP, El Comercio, etc.) |
| `url` | String | URL original |
| `status` | String | pending/processed/failed |
| `published_at/created_at` | DateTime | |

#### `Incident` (COP) — Incidentes COP (`cop_incidents`)
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | UUID PK | Identificador único |
| `incident_type` | String | Tipo (bloqueo_vial, sismo, incendio, etc.) |
| `title` | String | Título |
| `description` | Text | Descripción detallada |
| `status` | String | nuevo/en_evaluacion/confirmado/descartado/cerrado |
| `severity` | String | critico/alto/medio/bajo/informativo |
| `confidence` | Float | Confianza (0.0-1.0) |
| `source_system` | String | Sistema de origen |
| `location_text/region/province/district` | String | Datos geográficos |
| `lat/lng` | Float | Coordenadas |
| `geom` | Text | GeoJSON |
| `risk_score` | Float | Score de riesgo |
| `related_incident_ids` | JSON | IDs de incidentes relacionados |
| `evidence_urls` | JSON | URLs de evidencia |
| `tags` | JSON | Tags |
| `created_at/updated_at/confirmed_at/closed_at` | DateTime | Timestamps |
| `deleted_at` | DateTime | Borrado lógico (restaurable) |

#### Borrado lógico (soft delete) — NUEVO v1.2

A partir de v1.2, las entidades operativas no se eliminan físicamente: se marca `deleted_at` y se filtran por defecto (`deleted_at IS NULL`). Cada recurso expone `DELETE /{id}` (marca) y `POST /{id}/restore` (desmarca). Columnas añadidas vía Alembic:

| Tabla | Columnas añadidas | Migración |
|-------|-------------------|-----------|
| `cop_incidents` | `deleted_at` | `b7c4e1a9d2f6` |
| `cop_critical_assets` | `deleted_at` | `b7c4e1a9d2f6` |
| `cop_own_units` | `deleted_at`, `updated_at` | `a3f9b2c1d7e4` |
| `cop_operational_tasks` | `deleted_at`, `updated_at` | `a3f9b2c1d7e4` |
| `cop_decision_recommendations` | `deleted_at`, `updated_at` | `a3f9b2c1d7e4` |
| `cop_route_impacts` | `deleted_at`, `updated_at` | `a3f9b2c1d7e4` |
| `alerts` | `deleted_at`, `updated_at` | `a3f9b2c1d7e4` |
| `c2_correlation_groups` | `deleted_at` | `a3f9b2c1d7e4` |

> **Motivo:** `delete_incident` y `delete_critical_asset` hacían `db.delete()` físico, y las FK `ON DELETE CASCADE` de `cop_incident_updates`/`evidence`/`sources` se llevaban el historial auditable. El soft delete preserva la trazabilidad y permite restaurar.

Además, `RouteImpact.incident_id` pasa a ser **nullable** (permite registrar impactos de ruta sin incidente asociado).

#### Modelos COP Adicionales (12 tablas)
| Modelo | Tabla | Propósito |
|--------|-------|-----------|
| `IncidentUpdate` | `cop_incident_updates` | Historial de cambios en incidentes |
| `IncidentSource` | `cop_incident_sources` | Fuentes asociadas a incidentes |
| `IncidentEvidence` | `cop_incident_evidence` | Evidencia multimedia |
| `OperationalLayer` | `cop_operational_layers` | Capas del mapa COP |
| `LayerItem` | `cop_layer_items` | Items dentro de capas (jerárquico) |
| `CriticalAsset` | `cop_critical_assets` | Activos críticos (hospitales, bases, etc.) |
| `OwnUnit` | `cop_own_units` | Unidades propias (patrullas, drones, etc.) |
| `OperationalTask` | `cop_operational_tasks` | Tareas operacionales |
| `DecisionRecommendation` | `cop_decision_recommendations` | Recomendaciones automáticas |
| `Geofence` | `cop_geofences` | Geocercas con GeoJSON |
| `RouteImpact` | `cop_route_impacts` | Impacto en rutas |
| `CopSnapshot` | `cop_snapshots` | Instantáneas de estado |

#### Modelos SITREP (5 tablas)
| Modelo | Tabla | Propósito |
|--------|-------|-----------|
| `Source` | `sources` | Fuentes de información |
| `SourceReliability` | `source_reliability` | Confiabilidad de fuentes |
| `Watchlist` | `watchlists` | Listas de vigilancia |
| `AlertRule` | `alert_rules` | Reglas de alerta |
| `OperatorAction` | `operator_actions` | Acciones de operadores |
| `SituationReport` | `cop_sitrep_reports` | Informes SITREP |

#### Modelos C2 Graph (5 tablas)
| Modelo | Tabla | Propósito |
|--------|-------|-----------|
| `Entity` | `c2_entities` | Entidades del grafo |
| `EntityMention` | `c2_entity_mentions` | Menciones de entidades |
| `RelationshipEdge` | `c2_relationship_edges` | Aristas del grafo |
| `CorrelationGroup` | `c2_correlation_groups` | Grupos de correlación |
| `CampaignDetectionResult` | `c2_campaign_detections` | Campañas detectadas |
| `DecisionLog` | `c2_decision_logs` | Log de decisiones |

---

### 4.3 Esquemas Pydantic (9 archivos)

| Archivo | Schemas |
|---------|---------|
| `event.py` | `EventCreate`, `EventUpdate`, `EventResponse` |
| `alert.py` | `AlertResponse` |
| `user.py` | `UserCreate`, `UserLogin`, `UserResponse`, `Token` |
| `raw_item.py` | `RawItemCreate`, `RawItemResponse` |
| `nlp.py` | `NLPAnalyzeRequest`, `NLPAnalyzeResponse` |
| `cop.py` | `IncidentCreate/Update`, `OperationalLayerCreate/Update`, `CriticalAssetCreate/Update`, `OwnUnitCreate/Update`, `GeofenceCreate/Update`, `SnapshotResponse`, **`OperationalTaskCreate/Update/Out`**, **`RouteImpactCreate/Update/Out`**, **`RecommendationCreate/Update`**, etc. (v1.2) |
| `alert.py` | `AlertCreate`, `AlertUpdate`, `AlertOut`, `AlertListResponse` (CRUD ampliado en v1.2) |
| `sitrep.py` | `SitrepCreate`, `SitrepResponse`, `Source`, `Watchlist`, `AlertRule`, `OperatorAction` |
| `c2_enhanced.py` | Schemas para risk assessment, correlation, campaigns, entity graph, hotzones, timelines, decision logs + **`CorrelationGroupCreate/Update`** (v1.2) |

---

### 4.4 Rutas/Endpoints (30 routers)

| Router | Endpoints | Propósito |
|--------|-----------|-----------|
| `health` | `GET /health`, `/health/detailed`, `/health/ready` | Health check del sistema |
| `auth` | `POST /auth/register`, `POST /auth/login`, `GET /auth/check`, `GET /auth/users` | Autenticación |
| `users` | CRUD `/users/*` | Gestión de usuarios (admin) |
| `admin` | `/admin/*` | Administración del sistema (admin) |
| `audit` | `GET /audit/logs` | Logs de auditoría |
| `events` | CRUD `/events/*`, búsqueda, filtros geo | Gestión de eventos |
| `alerts` | **CRUD completo** `GET/POST /alerts`, `GET/PATCH/DELETE /alerts/{id}`, `POST /alerts/{id}/restore`, `PATCH /alerts/{id}/review`, `include_deleted` | Alertas (v1.2) |
| `raw_items` | CRUD, `POST /raw-items/ingest-demo`, `POST /raw-items/ingest-stream`, `GET /raw-items/alerts/realtime`, `GET /raw-items/events/{id}/risk` | Items crudos |
| `nlp` | `POST /nlp/analyze`, `POST /nlp/sentiment` | Análisis NLP |
| `kpis` | `GET /kpis` | KPIs del dashboard |
| `dashboard` | `GET /dashboard` | Datos completos del dashboard (usa caché externa) |
| `mapa` | `GET /mapa/events`, `GET /mapa/marcadores` | Eventos/marcadores georreferenciados (caché externa v1.2) |
| `tiles` | `GET /tiles/{style}/{z}/{x}/{y}.png`, `GET /tiles/cache/stats` | **Proxy de tiles con caché en disco (NUEVO v1.2, sin auth)** |
| `activity` | `GET /activity` | Feed de actividad reciente |
| `event_types` | `GET /event-types` | Agregación por tipo |
| `sources` | `GET /sources` | Estadísticas de fuentes |
| `entities` | `GET /entities` | Extracción de entidades |
| `bomberos` | `GET /bomberos/incidents` (`refresh=true` bypass caché) | Scraper Bomberos Perú |
| `sismos` | `GET /sismos/reportes` | IGP Sismos |
| `cnat` | `GET /cnat/eventos` | DHN Tsunamis |
| `sutran` | `GET /sutran/alertas` | SUTRAN Tráfico |
| `noticias` | `GET /noticias` | Google News RSS |
| `militares` | `GET /militares` | Noticias militares |
| `datacrim` | `GET /datacrim/*` | INEI Datacrim crimen |
| `cop` | CRUD `/c2/*` (incidents, layers, units, assets, geofences, routes, kpis, snapshots, timeline) + **soft delete/restore, tasks, route-impacts, recommendations** (v1.2) | COP completo |
| `sitrep` | CRUD `/sitrep/*` (reports, sources, watchlists, alert-rules, actions) | SITREP |
| `c2_enhanced` | `/c2/*` (risk-assessment, correlation, campaigns, entity-graph, hotzones, timeline, decisions) + **CRUD de grupos de correlación** (v1.2) | C2 avanzado |
| `ai` | `POST /ai/query`, `GET /ai/suggestions` | RAG Agent: consultas en lenguaje natural |
| `ml` | `GET /ml/*` | Estado de modelos ML |
| `files` | `POST/GET/DELETE /files/*`, `GET /files/{id}/download?variant=thumb` | Upload/download de archivos (miniatura v1.2) |

**Nuevos endpoints COP v1.2 (`/c2`):**

| Método | Ruta | Descripción |
|--------|------|-------------|
| `GET` | `/c2/incidents/deleted` | Incidentes eliminados lógicamente |
| `POST` | `/c2/incidents/{id}/restore` | Restaurar incidente |
| `GET` | `/c2/tasks` | Listar tareas (`include_deleted`) |
| `POST` | `/c2/tasks` | Crear tarea (body JSON) |
| `PATCH` | `/c2/tasks/{id}` | Actualizar tarea |
| `POST` | `/c2/tasks/{id}/complete` | Completar tarea |
| `DELETE` | `/c2/tasks/{id}` / `POST .../restore` | Borrado lógico / restaurar |
| `GET` | `/c2/route-impacts` | Listar impactos de ruta (`include_deleted`) |
| `POST/PATCH/DELETE` | `/c2/route-impacts[/{id}]` + `POST .../restore` | CRUD impacto de ruta |
| `GET` | `/c2/recommendations` | Listar recomendaciones (`incident_id`, `include_deleted`, `limit`) |
| `POST/PATCH/DELETE` | `/c2/recommendations[/{id}]` + `POST .../restore` | CRUD recomendaciones |
| `POST/PATCH/DELETE` | `/c2/resources/{id}` + `POST .../restore` | Borrado lógico de unidades propias |
| `POST/PATCH/DELETE` | `/c2/correlation/groups[/{id}]` + `POST .../restore` | CRUD grupos de correlación |

---

### 4.5 Servicios (28 módulos + subpaquetes)

#### `nlp_service.py` — Pipeline de NLP
- `nlp_analyze()`: Análisis completo (keywords, entidades peruanas, impacto, rumor, prioridad operacional)
- `analyze_entity_sentiment()`: Sentimiento por entidad
- `extract_geolocation()`: Extracción de coordenadas desde texto (patrones de coordenadas, KM markers)
- `_estimate_km_coordinates()`: Coordenadas aproximadas en carreteras principales
- `LOCATION_HIERARCHY`: Jerarquía de ubicaciones para 10+ ciudades peruanas

#### `geo_service.py` — Entidades geográficas peruanas
- `PERU_DISTRICTS`: 80+ distritos peruanos
- `PERU_HIGHWAYS`: 16+ carreteras principales
- `PERU_MILITARY_BASES`: 16+ bases militares
- `PERU_GOV_INSTITUTIONS`: 25+ instituciones gubernamentales
- `extract_peru_named_entities()`: Extracción de entidades nombradas peruanas
- `extract_impact()`: Extracción de impacto (fallecidos, heridos, daños materiales)
- `detect_rumor()`: Detección de rumores (8 indicadores + credibilidad de fuentes)
- `generate_summary()`: Generación de resumen por relevancia
- `extract_keywords()`: Extracción TF con stopwords
- `operational_ranking()`: Priorización operacional del texto

#### `embedding_service.py` — Embeddings
- Modelo: `all-MiniLM-L6-v2` (384 dimensiones)
- `get_embedding()`: Codificación de texto
- `cosine_similarity()`: Similitud del coseno

#### `event_engine.py` — Motor de eventos
- `find_similar_event()`: Búsqueda de eventos similares por embedding (umbral 0.78)
- `apply_spike()`: Detección de picos
- `process_event()`: Pipeline completo — dedup por similitud, actualización de menciones, resolución de coordenadas, scoring de riesgo, generación de alertas

#### `spike_detector.py` — Detección de picos
- Algoritmo de ventana temporal (1h vs 6h baseline)
- `normalized_spike = min(ratio/5, 1.0)`
- Threshold configurable (0.6)

#### `event_classifier.py` — Clasificación de eventos
- Clasificación por palabras clave en texto (security, natural_disaster, social_event, organizational, general)

#### `ingestion_service.py` — Ingesta de datos
- `generate_demo_items()`: 10 items mock realistas
- `fetch_rss_peru()`: 12 fuentes RSS peruanas
- `scrape_rpp()`: Scraping directo de RPP
- `fetch_newsapi()`: NewsAPI (Perú, español)
- `fetch_gnews()`: GNews API
- `fetch_google_news_peru()`: Google News RSS
- `enrich_with_full_content()`: Extracción de contenido completo con trafilatura
- `filter_peru()`: Filtro por keywords peruanas
- `ingest_real_to_kafka()`: Orquestación completa de ingesta

#### `websocket_manager.py` — Gestión de WebSockets
- `connect/disconnect/broadcast`: Conexiones asíncronas
- `broadcast_sync()`: Broadcast seguro desde hilos sincrónicos

#### `external_event_service.py` — Eventos externos
- Deduplicación por `(source, external_id)`

#### `graph_service.py` — Grafo de entidades
- Construcción de grafos de entidades, centralidad, extracción de relaciones

---

### 4.6 Pipeline de Streaming (Kafka)

#### `streaming/pipeline.py` — Orquestador
Inicia 3 hilos daemon:
1. **NLP Consumer**
2. **Event Consumer**
3. **Risk Consumer**

#### `streaming/nlp_consumer.py` — Consumidor NLP
- Lee de `raw-items`
- Ejecuta `analyze()` (NLP completo)
- Produce a `nlp-results`

#### `streaming/event_consumer.py` — Consumidor de Eventos
- Lee de `nlp-results`
- Ejecuta `process_event()` (dedup, spike, riesgo)
- Cachea en Redis
- Produce a `event-results`

#### `streaming/risk_consumer.py` — Consumidor de Riesgos
- Lee de `event-results`
- Calcula riesgo con `calculate_risk()`
- Genera alertas con `generate_alert_if_needed()`
- Cachea en Redis
- Produce a `risk-results` y `alerts`

**Flujo completo:**
```
raw-items → NLP Consumer → nlp-results → Event Consumer → event-results → Risk Consumer → risk-results + alerts
```

---

### 4.7 Motor de Riesgos

Estructura en `services/risk_engine/`:

#### `signals.py` — 21 señales de riesgo
| Señal | Peso | Descripción |
|-------|------|-------------|
| `mentions_signal` | v1: 0.10 | Min(mentions/10, 1.0) |
| `type_signal` | v1: 0.15 | Score por tipo de evento (security=0.85, natural_disaster=0.90, etc.) |
| `velocity_signal` | v1: 0.10 | Menciones por hora |
| `spike_signal` | v1: 0.10 | Spike score del evento |
| `geo_risk_signal` | v1: 0.10 | Riesgo geográfico por ubicación (Lima=0.8) |
| `sentiment_signal` | v1: 0.10 | Palabras negativas/positivas |
| `source_diversity_signal` | v1: 0.10 | Min(diversity/5, 1.0) |
| `entity_network_signal` | v1: 0.10 | Densidad de entidades |
| `location_presence_signal` | v1: 0.05 | 0.7 si tiene ubicación |
| `source_reputation_signal` | v1: 0.05 | Reputación de fuentes |
| `temporal_signal` | v1: 0.05 | Hora del día (nocturno=mayor riesgo) |
| `population_exposure_signal` | - | Exposición poblacional (Lima=0.9) |
| `critical_infrastructure_signal` | - | Cercanía a infraestructura crítica |
| `route_disruption_signal` | - | Afectación de rutas |
| `operational_impact_signal` | - | Impacto operacional compuesto |
| `confidence_score_signal` | - | Confianza basada en fuentes |
| `duplicate_probability_signal` | - | Probabilidad de duplicado |
| `misinformation_risk_signal` | - | Riesgo de desinformación |
| `escalation_probability_signal` | - | Probabilidad de escalamiento |
| `resource_distance_signal` | - | Distancia a recursos (inversa) |
| `response_time_signal` | - | Tiempo de respuesta (inverso) |

#### `aggregator.py` — Agregación de señales
- **V1**: 11 señales con pesos fijos que suman 1.0
- **V2 (Operacional)**: 5 componentes compuestos:
  - `threat` (0.30): amenaza
  - `vulnerability` (0.20): vulnerabilidad
  - `exposure` (0.15): exposición
  - `velocity` (0.20): velocidad
  - `confidence` (0.15): confianza

#### `engine.py` — Cálculo y alertas
- `calculate_risk()`: Combina señales v1 y operacional
- `classify_risk()`: `bajo < 0.3`, `medio < 0.6`, `alto < 0.8`, `critico >= 0.8`
- `build_alert_message()`: Mensaje descriptivo en español
- `generate_alert_if_needed()`: Crea alerta y broadcast por WebSocket

#### `risk_engine_v2.py` — V2 para incidentes COP
- 10 señales con pesos para incidentes (no eventos)
- Clasificación: critico(90-100), alto(75-89), medio(50-74), bajo(25-49), informativo(0-24)
- Incluye `_generate_recommendation()` con recomendaciones accionables
- `evaluate_incident()`: Evaluación completa de un incidente

---

### 4.8 Motor de Correlación

#### `correlation_engine_v2.py` — Correlación multi-señal

**Pesos de correlación:**
- Semántica: 0.25 (embeddings)
- Espacial: 0.20 (distancia geográfica, máx 10km)
- Temporal: 0.15 (ventana de 120 min)
- Entidades: 0.10 (intersección de entidades)
- Narrativa: 0.10 (keywords compartidas)
- Fuente: 0.05
- Tipo de evento: 0.05
- Infraestructura: 0.05
- Ruta: 0.05

**Funcionalidades:**
- `compute_correlation_score()`: Score compuesto ponderado
- `find_duplicates()`: Umbral 0.85 (hash + semántica)
- `detect_coordinated_campaign()`: Detección de campañas coordinadas (mín 3 eventos, ventana 120 min)
- `cluster_events()`: Clustering con umbral 0.45
- `run_correlation()`: Correlación completa desde DB
- `consolidate_group_to_incident()`: Consolidación de grupo correlacionado a incidente COP

---

### 4.9 Sistema COP (Common Operating Picture)

#### `cop_service.py` — Servicio central COP (v1.2)

**Gestión de incidentes:**
- CRUD completo (crear, actualizar, confirmar, descartar, cerrar, eliminar)
- Filtros por tipo, severidad, estado, región, búsqueda, rango temporal
- Ordenamiento por severidad (crítico primero)
- KPIs en tiempo real: incidentes activos, alertas críticas, eventos última hora, rutas afectadas, recursos disponibles
- **Soft delete**: `delete_incident()` marca `deleted_at` (antes hacía DELETE físico con cascada), `restore_incident()` restaura, `list_deleted_incidents()` lista la papelera

**Tareas operacionales (`cop_operational_tasks`) — NUEVO v1.2:**
- `list_operational_tasks()` / `create_operational_task()` / `update_operational_task()` / `delete_operational_task()` / `restore_operational_task()`
- `_sync_unit_status()`: sincroniza el estado de la unidad asignada (`asignado`/`disponible`) al crear, reasignar, completar o cancelar tareas
- Broadcast WebSocket: `task_created`, `task_updated`, `task_deleted`

**Impactos de ruta (`cop_route_impacts`) — NUEVO v1.2:**
- CRUD + soft delete/restore, broadcast `route_impact_created/updated/deleted`

**Recomendaciones (`cop_decision_recommendations`) — NUEVO v1.2:**
- CRUD + soft delete/restore, listado global o por incidente, broadcast `recommendation_created/updated/deleted`

**Unidades propias y activos críticos:**
- `delete_own_unit()`/`restore_own_unit()`, `delete_critical_asset()` (ahora soft delete)/`restore_critical_asset()`

**Recomendaciones automáticas:**
- 9 tipos de incidente con recomendaciones específicas (bloqueo_vial, sismo, incendio, inundación, accidente_tránsito, protesta, criminalidad, huaico, accidente_aéreo)

**Capas operacionales:**
- 11 capas predefinidas sembradas automáticamente:
  1. Criminalidad (rojo, círculo)
  2. Vías/SUTRAN (naranja, polilínea)
  3. Sismos/IGP (amarillo, círculo)
  4. INDECI/Emergencias (rojo, marcador)
  5. Bomberos (rojo, marcador)
  6. Noticias (púrpura, marcador)
  7. Redes Sociales (púrpura, marcador)
  8. Clima (cian, marcador)
  9. Infraestructura Crítica (azul, marcador)
  10. Unidades Propias (verde, marcador)
  11. Mapa de Calor (heatmap con gradiente)

**Activos críticos:**
- Gestión de hospitales, bases militares, comisarías, aeropuertos, puertos, centrales eléctricas, puentes

**Unidades propias:**
- Patrullas, vehículos, drones, brigadas, convoyes con estado, ubicación, ETA

**Geocercas:**
- Polígonos GeoJSON con alertas de entrada/salida

**Rutas afectadas:**
- Nivel de impacto, rutas alternativas, geometría

**Snapshots:**
- Instantáneas del estado operacional

**Broadcast WebSocket:**
- Eventos en tiempo real: `new_incident`, `incident_updated`, `incident_deleted`, `layer_update`, `resource_updated`, `geofence_update`

---

### 4.10 Sistema SITREP

#### `sitrep_service.py` — Generación de informes

**Estructura del SITREP:**
- `id`: Formato `SITREP-YYYYMMDD-HHMMSS-NNN`
- Datos agregados: total eventos, score promedio/máximo, nivel de riesgo
- Distribución de riesgo: crítico/alto/medio/bajo
- Top 10 eventos por riesgo
- Desglose por tipo de evento
- Incidente asociado (opcional)
- Exportación a texto plano con `to_text()`

**Alcances:**
- `general`: Últimos 20 eventos
- Por incidente: Eventos relacionados
- Por lista de IDs: Eventos específicos

---

### 4.11 Scrapers y Fuentes Externas

| Servicio | Fuente | Datos | Intervalo |
|----------|--------|-------|-----------|
| `bomberos_service.py` | Bomberos Perú Web | Incendios, rescates, MATPEL | 15 min |
| `sismos_service.py` | IGP API | Sismos, magnitud, epicentro | 15 min |
| `cnat_service.py` | DHN Web | Alertas de tsunami | 15 min |
| `sutran_service.py` | SUTRAN API | Alertas de tráfico, bloqueos | 15 min |
| `noticias_service.py` | Google News RSS | Noticias Perú | 15 min |
| `militares_service.py` | Google News RSS | Noticias militares/seguridad | 15 min |
| `datacrim_service.py` | INEI ArcGIS | Datos de criminalidad | 15 min |
| `scrapers.py` | Múltiples sitios | Scraping general | 15 min |

**Caché de fuentes externas (NUEVO v1.2):** los endpoints de fuentes y el dashboard comparten *fetchers* cacheados en Redis (`routes/mapa.py`: `fetch_bomberos_raw`, `fetch_sismos_raw`, `fetch_cnat_raw`, `fetch_sutran_raw`, `fetch_noticias_raw`, `fetch_militares_raw`). TTL de 300 s con `cached_json()` y lock anti-estampida, de modo que el dashboard no vuelve a scrapear lo que una página acaba de pedir. `/bomberos/incidents?refresh=true` fuerza la recarga.

---

### 4.12 RAG Agent (Retrieval-Augmented Generation) — NUEVO v1.1

#### `services/rag_service.py` — Servicio RAG

**Arquitectura:**
```
Pregunta del usuario → get_embedding() → pgvector search / cosine fallback
  → Contexto (events + incidents + alerts) → Respuesta formateada
```

**Funcionalidades:**
- `search_similar_events()`: Búsqueda semántica con pgvector (orden por `<=>` operator)
- `_fallback_search_events()`: Fallback a cosine similarity in-memory si pgvector no está disponible
- `search_recent_alerts()`: Últimas 5 alertas por fecha
- `search_active_incidents()`: Incidentes activos ordenados por prioridad+riesgo
- `build_rag_context()`: Orquesta búsquedas sobre todas las fuentes de datos
- `format_context_for_llm()`: Serializa contexto a texto estructurado para LLM
- `generate_answer_from_context()`: Respuesta basada en reglas (sin LLM externo)
- `rag_query()`: Función principal que ejecuta el pipeline completo

**Filtros soportados:**
- `location_filter`: Búsqueda por ubicación (ILIKE en location/region/district)
- `risk_filter`: Filtrado por nivel mínimo de riesgo (critico/alto/medio/bajo)

**Integración con LLM:**
El servicio está diseñado para integrarse con cualquier API compatible con OpenAI:
- OpenAI GPT-4
- Mistral AI
- Llama 3 (vía Ollama)
- Cualquier API OpenAI-compatible

Para activar: configurar `LLM_API_KEY` y `LLM_API_URL` en `.env`.

#### `routes/ai.py` — Endpoints RAG

| Endpoint | Método | Auth | Descripción |
|----------|--------|------|-------------|
| `POST /ai/query` | POST | Yes | Consulta OSINT en lenguaje natural |
| `GET /ai/suggestions` | GET | Yes | Sugerencias basadas en datos disponibles |

**Request body para `/ai/query`:**
```json
{
  "query": "¿Qué eventos de alto riesgo hay en Lima?",
  "location": "Lima",
  "risk_level": "alto"
}
```

**Response:**
```json
{
  "answer": "Analizando datos para: \"¿Qué eventos de alto riesgo hay en Lima?\"\nSe encontraron 3 eventos...",
  "events_found": 3,
  "incidents_found": 1,
  "alerts_found": 2,
  "sources": ["Evento #1: Sismo en Lima", "Incidente #5: Bloqueo vial"]
}
```

---

### 4.13 Borrado Lógico (Soft Delete) y CRUD de Recursos COP — NUEVO v1.2

El sistema incorpora un patrón uniforme de **borrado lógico** y **CRUD genérico** para los recursos operativos del COP. La lógica se centraliza en `cop_service.py` y `c2_enhanced.py`, exponiendo siempre el par `DELETE` + `POST /restore` y el parámetro `include_deleted` en los listados.

**Recursos con ciclo de vida completo (crear / editar / eliminar lógico / restaurar):**

| Recurso | Endpoint base | Servicio frontend |
|---------|---------------|-------------------|
| Incidentes | `/c2/incidents` | `c2.service.ts` |
| Unidades propias | `/c2/resources` | `resources.service.ts` |
| Tareas operacionales | `/c2/tasks` | `tasks.service.ts` |
| Impactos de ruta | `/c2/route-impacts` | `copCrud.service.ts` |
| Alertas | `/alerts` | `copCrud.service.ts` |
| Recomendaciones | `/c2/recommendations` | `copCrud.service.ts` |
| Grupos de correlación | `/c2/correlation/groups` | `copCrud.service.ts` |
| Activos críticos | `/c2/assets` | — |

**Convenciones:**
- Listados filtran `deleted_at IS NULL` por defecto; `?include_deleted=true` muestra la papelera.
- Eliminar = marcar `deleted_at = utcnow()` (no borra filas; preserva el historial y las FK).
- Restaurar = `deleted_at = None`.
- Cada mutación emite un evento WebSocket (`*_deleted`, `*_updated`, `*_created`, `*_restored`).

**Endurecimiento de la ingesta (v1.2):** `auth.register` ya **no acepta el rol enviado por el cliente**; todo registro público se crea como `viewer` (evita auto-escalada de privilegios).

---

### 4.14 Proxy de Tiles y Basemaps de Mapas — NUEVO v1.2

#### `routes/tiles.py` — Proxy de tiles con caché en disco

**Motivación medida:** desde la red de operación, cada tile de Esri tarda ~350 ms; servido desde disco tarda ~1 ms. El proxy descarga el tile la primera vez y luego lo sirve localmente.

**Estilos (whitelist estricta para no ser proxy abierto):**

| Estilo | Servicio Esri | Max zoom |
|--------|---------------|----------|
| `streets` | World_Street_Map | 19 |
| `satellite` | World_Imagery | 19 |
| `satellite-labels` | World_Boundaries_and_Places | 19 |
| `topo` | World_Topo_Map | 19 |
| `dark` | Canvas/World_Dark_Gray_Base | 16 |
| `dark-labels` | Canvas/World_Dark_Gray_Reference | 16 |

**Características:**
- Caché en `.tilecache/` (TTL 30 días, `Cache-Control: max-age=86400`), tamaño máximo de tile 4 MB.
- **Un solo fetch por tile**: lock por clave (`threading.Lock`) para que N pestañas no lancen N peticiones a Esri.
- Endpoint **sin autenticación a propósito**: Leaflet carga tiles como `<img src>`, que no puede enviar el header `Authorization`.
- Exento de rate limit global (`EXEMPT_PREFIXES`).
- `GET /tiles/cache/stats`: tamaño del caché y tiles por estilo.
- **Limitación conocida:** los estilos vectoriales de Esri no tienen datos de calle a z≥17 en la costa de Lima (Miraflores, San Isidro, Barranco, etc.); es una limitación del proveedor, no del proxy.

#### `scripts/preseed_tiles.py` — Precarga del caché

- Descarga masiva reanudable (ThreadPoolExecutor, 10 workers) de Lima (bounds por defecto) o Perú.
- Uso: `python -m scripts.preseed_tiles [--max-zoom 17] [--styles streets,satellite] [--bounds lima|peru|"lat0,lon0,lat1,lon1"]`.

---

### 4.15 Utilidades

| Archivo | Propósito |
|---------|-----------|
| `coords.py` | Mapa de 100+ coordenadas de ubicaciones peruanas + `resolve_coords()` |
| `text_cleaner.py` | Limpieza HTML, normalización whitespace, preservación caracteres español, extracción de resumen |
| `vector_utils.py` | Serialización numpy array ↔ JSON para embeddings 384d |

---

## 5. FRONTEND (React/TypeScript)

### 5.1 Estructura General

```
frontend/src/
├── main.tsx                    # Entry point React 19
├── App.tsx                     # Root component (React Router 7 + lazy, ErrorBoundary, Suspense)
├── index.css                   # Tailwind v4, custom properties, Leaflet overrides
├── config/
│   └── basemaps.ts             # Definición de basemaps Esri + persistencia en localStorage
├── utils/
│   ├── api.ts                  # API_BASE, ApiClient, authHeaders, token refresh, downloadFile
│   └── cn.ts                   # Classnames utility
├── types/                      # 13 archivos de tipos TypeScript
│   ├── index.ts                # Re-exports
│   ├── status.ts               # IncidentStatus, TaskStatus, STATUS_BADGE
│   ├── cop.ts                  # ~25 interfaces y tipos COP
│   ├── sutran.ts, cnat.ts, noticias.ts, sismos.ts
│   ├── delito.ts, bomberos.ts, datacrim.ts, militares.ts
│   └── leaflet.heat.d.ts      # Declaraciones leaflet.heat
├── store/                      # 8 stores Zustand
│   ├── useAuthStore.ts         # Auth + persist
│   ├── useCopStore.ts          # COP completo (soft delete/restore, clearError)
│   ├── useDelitoStore.ts       # Datos crimen
│   ├── useRiskStore.ts         # Riesgo, hotzones, campañas
│   ├── useWebSocketStore.ts    # WebSocket auto-reconnect
│   ├── useResourceStore.ts     # Recursos CRUD + delete/restore + showDeleted
│   ├── useSitrepStore.ts       # SITREP
│   └── useStore.ts             # Hook genérico
├── services/                   # 10 API clients
│   ├── c2.service.ts           # COP API (+ restoreIncident, listDeletedIncidents)
│   ├── copCrud.service.ts      # CRUD genérico: route-impacts, alerts, recommendations, correlation groups
│   ├── risk.service.ts         # Riesgo/correlación
│   ├── resources.service.ts    # Recursos (+ remove/restore)
│   ├── layerData.service.ts    # Capas
│   ├── datacrim.service.ts     # Datacrim INEI
│   ├── sitrep.service.ts       # SITREP
│   ├── importToCop.ts          # Importación a COP
│   ├── files.service.ts        # Archivos (+ open/thumbnail)
│   └── tasks.service.ts        # Tareas (CRUD JSON + setStatus)
├── components/
│   ├── ProtectedRoute.tsx      # Guard de autenticación
│   ├── header/Header.tsx       # Navbar superior (+ BasemapSwitcher)
│   ├── sidebar/Sidebar.tsx     # Navegación lateral (+4 items COP)
│   ├── ui/ConfirmModal.tsx     # Modal de confirmación
│   ├── map/
│   │   ├── BaseTiles.tsx       # Capa base + rótulos del basemap activo
│   │   ├── BasemapSwitcher.tsx # Selector de mapa base y toggle de rótulos
│   │   ├── FitBoundsOnce.tsx   # Encuadre único (no resetea el zoom del usuario)
│   │   ├── mapPerf.ts          # Ajustes de rendimiento compartidos
│   │   ├── CrimeHeatmap.tsx    # Mapa de calor crimen
│   │   └── DelitoMap.tsx       # Mapa de delitos
│   ├── pages/                  # 12 páginas principales
│   │   ├── LoginPage.tsx
│   │   ├── CopPage.tsx         # Centro de comando
│   │   ├── DelitoUnificadoPage.tsx
│   │   ├── BomberosPage.tsx
│   │   ├── SutranPage.tsx
│   │   ├── SismosCnatUnificadoPage.tsx
│   │   ├── NoticiasPage.tsx
│   │   ├── MilitaresPage.tsx
│   │   ├── ConfigPage.tsx
│   │   ├── UsersPage.tsx
│   │   ├── AuditPage.tsx
│   │   └── ProfilePage.tsx
│   └── cop/                    # 23 componentes COP
│       ├── CopMap.tsx, CopToolbar.tsx, CopKpiBar.tsx
│       ├── CommandKpiCards.tsx, IncidentDetailDrawer.tsx
│       ├── SeverityBadge.tsx, LayerControlPanel.tsx
│       ├── LayerRenderer.tsx, LayerAdminPanel.tsx
│       ├── LayerItemsManager.tsx, HeatmapLayer.tsx
│       ├── GeofenceLayer.tsx, CriticalAssetsLayer.tsx
│       ├── CriticalAssetManager.tsx, RouteImpactLayer.tsx
│       ├── RiskScorePanel.tsx, SitrepGenerator.tsx
│       ├── RecommendationsPanel.tsx, ResourcesPanel.tsx
│       ├── TimelinePanel.tsx, CorrelationPanel.tsx
│       ├── DecisionLogPanel.tsx, LiveAlertToast.tsx
└── pages/                      # 8 páginas adicionales
    ├── SitrepPage.tsx
    ├── RiskAnalyticsPage.tsx
    ├── ResourcesPage.tsx        # + editar/eliminar/restaurar
    ├── TasksPage.tsx            # + editar/eliminar/restaurar
    ├── CopResourcePage.tsx      # CRUD genérico configurable (v1.2)
    └── CopResourcePages.tsx     # RouteImpacts, Alerts, Recommendations, CorrelationGroups
```

### 5.2 Gestión de Estado (Zustand)

| Store | Estado | Acciones |
|-------|--------|----------|
| `useAuthStore` | token, user, loading | login, logout, checkAuth, refreshAuth |
| `useCopStore` | incidents, layers, resources, assets, geofences, routes, kpis, timeline, recommendations | CRUD completo + fetch, deleteIncident/restoreIncident, clearError |
| `useDelitoStore` | crimes, filters, pagination, heatmap | fetch with filters |
| `useRiskStore` | risk evaluation, hotzones, campaigns, correlations | evaluate, detect campaigns |
| `useWebSocketStore` | socket, connected, reconnect | connect, disconnect, dispatch events |
| `useResourceStore` | resources (personnel, vehicles, equipment), filters.showDeleted | CRUD + delete/restore, búsqueda local |
| `useSitrepStore` | reports, loading | generate, list, preview |
| `useStore` | Generic reactive state slices | - |

### 5.3 Servicios/APIs

**`utils/api.ts`**: Cliente HTTP base con:
- `API_BASE` desde variable de entorno
- `authHeaders()`: Inyección de token JWT
- `apiFetch()`: Fetch wrapper con refresh automático en 401
- `ApiClient` class: get/post/patch/delete/upload/download

**Services específicos** (todos usan `ApiClient`):
- `c2.service.ts`: Endpoints COP (/c2/*), incluye `restoreIncident` y `listDeletedIncidents`
- `copCrud.service.ts` (v1.2): CRUD genérico para `/c2/route-impacts`, `/alerts`, `/c2/recommendations` y `/c2/correlation/groups`; `unwrap()` normaliza las respuestas con forma `{ alerts: [...] }`
- `risk.service.ts`: Evaluación de riesgo, hotzones, campañas
- `sitrep.service.ts`: Generación y listado de SITREP
- `resources.service.ts`: CRUD de recursos + `remove`/`restore`
- `tasks.service.ts`: CRUD de tareas (JSON body), `setStatus`, `complete`, `remove`, `restore`
- `files.service.ts`: subida/descarga, `open()` y miniaturas
- `datacrim.service.ts`: Datos INEI
- `layerData.service.ts`: Datos de capas
- `importToCop.ts`: Importación de fuentes externas a COP

### 5.4 Componentes y Páginas

**App.tsx**: Componente raíz con:
- **React Router 7** (`react-router-dom`) con `Routes`/`Route`, `Navigate` y `lazy()` + `Suspense` para code-splitting
- 20 rutas registradas: `/cop`, `/mapadelito` (default), `/risk`, `/sitrep`, `/resources`, `/tasks`, `/route-impacts`, `/alerts`, `/recommendations`, `/correlation-groups`, `/bomberos`, `/sutran`, `/sismos`, `/noticias`, `/militares`, `/config`, `/users`, `/audit`, `/profile`
- `ProtectedRoute` (auth) + `ErrorBoundary` envolviendo el contenido
- Theme toggle (dark/light) con persistencia en localStorage
- Layout: Sidebar + Header + Main content

**Páginas principales:**

| Página | Descripción |
|--------|-------------|
| **CopPage** | Centro de Comando y Control: mapa, panel de capas, drawer de detalle, KPI bar, timeline, recursos, riesgo, correlación, recomendaciones, activos críticos, alertas en vivo, SITREP |
| **RiskAnalyticsPage** | Dashboard de riesgo: hotzones map, campañas, correlación, evaluación de riesgo |
| **SitrepPage** | Lista de SITREP, generación, vista previa, copia/descarga |
| **DelitoUnificadoPage** | Mapa de criminalidad unificado: markers + heatmap, filtros |
| **BomberosPage** | Mapa de incidentes de bomberos + tabla |
| **SutranPage** | Alertas viales con mapa + tabla filtrable, auto-refresh 2min |
| **SismosCnatUnificadoPage** | Sismos + tsunamis unificados, auto-refresh 2min |
| **NoticiasPage** | Feed de noticias con búsqueda, filtros, valor scoring |
| **MilitaresPage** | Visor de inteligencia militar |
| **ResourcesPage** | Gestión de recursos con tabla, CRUD, asignación, edición, borrado lógico y restauración |
| **TasksPage** | Lista/kanban de tareas operacionales con edición, borrado lógico y restauración |
| **RouteImpactsPage** (v1.2) | CRUD de impactos de ruta (vía `CopResourcePage`) |
| **AlertsPage** (v1.2) | CRUD de alertas con severidad, estado y score |
| **RecommendationsPage** (v1.2) | CRUD de recomendaciones de decisión |
| **CorrelationGroupsPage** (v1.2) | CRUD de grupos de correlación |
| **LoginPage** | Formulario de autenticación |

> Las 4 páginas v1.2 reutilizan el componente genérico `CopResourcePage`, que genera tabla + modal de alta/edición a partir de una `ResourceConfig` declarativa (campos, columnas, defaults) y expone acciones de crear/editar/eliminar/restaurar.

### 5.5 Sistema COP - Componentes de Mapa

23 componentes especializados para el Centro de Operaciones:

| Componente | Función |
|------------|---------|
| `CopMap.tsx` | Mapa Leaflet principal con markers, popups, geocercas, activos, rutas, heatmap, capas |
| `CopToolbar.tsx` | Barra de herramientas con filtros, zooms, fullscreen |
| `CopKpiBar.tsx` | KPIs horizontales en tiempo real |
| `IncidentDetailDrawer.tsx` | Drawer lateral con detalle de incidente, evaluación de riesgo, acciones |
| `LayerControlPanel.tsx` | Panel de control de capas toggle |
| `LayerRenderer.tsx` | Renderizado multi-tipo de capas |
| `HeatmapLayer.tsx` | Capa de mapa de calor Leaflet.heat |
| `GeofenceLayer.tsx` | Polígonos de geocercas |
| `CriticalAssetsLayer.tsx` | Markers de activos críticos |
| `RouteImpactLayer.tsx` | Líneas de rutas afectadas |
| `RiskScorePanel.tsx` | Panel de scoring de riesgo |
| `SitrepGenerator.tsx` | Generador de SITREP desde COP |
| `RecommendationsPanel.tsx` | Recomendaciones automáticas |
| `ResourcesPanel.tsx` | Asignación y seguimiento de recursos |
| `TimelinePanel.tsx` | Línea de tiempo del incidente |
| `CorrelationPanel.tsx` | Análisis de correlación |
| `DecisionLogPanel.tsx` | Log de decisiones con auditoría |
| `LiveAlertToast.tsx` | Notificaciones toast en tiempo real |

### 5.6 Mapas Base, Rótulos y Rendimiento — NUEVO v1.2

Anteriormente cada mapa incrustaba su propio `TileLayer` de CARTO dark. Ahora todos los mapas (COP, Delito, Bomberos, SUTRAN, Sismos/CNAT) comparten la misma infraestructura de mapas.

| Archivo | Función |
|---------|---------|
| `config/basemaps.ts` | Catálogo de basemaps (satellite, streets, topo, dark) con `url`, `labelsUrl`, atribución y `maxZoom`; persistencia de selección y rótulos en `localStorage`; evento `basemapchange` |
| `components/map/BaseTiles.tsx` | Renderiza la capa base del basemap activo + capa de rótulos opcional; `useBasemap()` reactivo |
| `components/map/BasemapSwitcher.tsx` | Selector de mapa base + botón de mostrar/ocultar rótulos (en el Header) |
| `components/map/FitBoundsOnce.tsx` | Encuadra una sola vez (evita que el polling resetee el encuadre del usuario); `resetKey` fuerza re-encuadre al cambiar de vista |
| `components/map/mapPerf.ts` | `MAP_PERF` (`preferCanvas`, `fadeAnimation:false`, `worldCopyJump`), `BASE_TILE_PERF` y `LABEL_TILE_PERF` (los rótulos se piden solo cuando el mapa queda quieto) |

**Basemaps disponibles** (servidos por el proxy `/tiles/`): Satélite (+rótulos), Calles, Topográfico y Oscuro (+rótulos). Por defecto: **Calles con rótulos** (es el proveedor que mantiene nombres de calle hasta z19).

**Rendimiento de mapas:**
- `MapResizer` usa un único `requestAnimationFrame` por lote de redimensionados (`invalidateSize({ pan: false })`).
- `preferCanvas` dibuja vectores/polilíneas en canvas en vez de nodos DOM.
- `FitBoundsOnce` reemplaza a los antiguos `FitBounds` que re-encuadraban en cada refresh por polling.

---

## 6. INFRAESTRUCTURA DOCKER

### Servicios (docker-compose.yml)

| Servicio | Imagen | Puertos | Dependencias |
|----------|--------|---------|--------------|
| `db` | postgres:15 | 5433:5432 | - |
| `redis` | redis:7 | 6379:6379 | - |
| `zookeeper` | cp-zookeeper:7.5.0 | 2181 | - |
| `kafka` | cp-kafka:7.5.0 | 9092, 9093 | zookeeper |
| `backend` | build: ./backend | 8001:8000 | db, redis, kafka |
| `frontend` | build: ./frontend | 3000:3000 | backend |

### Backend Dockerfile
```dockerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y gcc g++ build-essential libffi-dev
RUN pip install -r requirements.txt && python -m spacy download es_core_news_sm
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### Frontend Dockerfile
```dockerfile
FROM node:20-alpine
RUN npm install
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```

### Red
- Red bridge: `osint_network`
- Volumen persistente: `postgres_data`

### Caché de tiles (v1.2)
- Directorio `.tilecache/` (configurable con `TILE_CACHE_DIR`), ignorado por git.
- Se recomienda montarlo como volumen persistente en producción para no perder la precarga entre reinicios.
- `GET /tiles/cache/stats` reporta tamaño total y por estilo.

---

## 7. PIPELINE DE PROCESAMIENTO

### Flujo completo de datos

```
                    ┌──────────────┐
                    │   Fuentes    │
                    │  RSS/API/Web │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │   Ingesta    │
                    │  (Kafka)     │
                    │ raw-items    │
                    └──────┬───────┘
                           │
                    ┌──────▼───────┐
                    │ NLP Consumer │
                    │ - Entidades  │
                    │ - Keywords   │
                    │ - Resumen    │
                    │ - Geoloc     │
                    │ - Rumor      │
                    └──────┬───────┘
                           │ nlp-results
                    ┌──────▼───────┐
                    │Event Consumer│
                    │ - Embedding  │
                    │ - Dedup      │
                    │   (sim. 0.78)│
                    │ - Spike      │
                    │ - Riesgo v1  │
                    │ - Alerta     │
                    └──────┬───────┘
                           │ event-results
                    ┌──────▼───────┐
                    │Risk Consumer │
                    │ - Risk v1/v2 │
                    │ - Clasif.    │
                    │ - Alerta DB  │
                    │ - WS Broadcast│
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
       ┌──────▼───┐ ┌─────▼────┐ ┌────▼────┐
       │ risk-    │ │  alerts  │ │  Redis  │
       │ results  │ │  (Kafka) │ │  Cache  │
       └──────────┘ └──────────┘ └─────────┘
                           │
                    ┌──────▼───────┐
                    │  Frontend    │
                    │  WebSocket   │
                    │  + REST API  │
                    └──────────────┘
```

### Tópicos Kafka
| Topic | Producer | Consumer | Data |
|-------|----------|----------|------|
| `raw-items` | Ingesta (API/RSS) | NLP Consumer | Datos crudos sin procesar |
| `nlp-results` | NLP Consumer | Event Consumer | Texto enriquecido con NLP |
| `event-results` | Event Consumer | Risk Consumer | Eventos procesados |
| `risk-results` | Risk Consumer | - | Resultados de riesgo |
| `alerts` | Risk Consumer | - | Alertas generadas |

---

## 8. SEGURIDAD Y AUTENTICACIÓN

### Autenticación
- **JWT** (HS256) con expiración configurable (default 24h)
- **Refresh tokens** (default 7 días)
- **API Key** alternativa para integraciones
- Auto-generación de secret JWT en desarrollo (warning en producción)

### Autorización
- **Jerarquía de roles**: admin(3) > analyst(2) > viewer(1)
- **Protección de rutas**: `require_role()` decorator
- **Auditoría**: `log_audit()` registra todas las acciones
- **Registro público restringido (v1.2)**: `POST /auth/register` ignora el rol enviado por el cliente y siempre asigna `viewer` (evita auto-escalada de privilegios)

### Rate Limiting (v1.1 Reforzado)
- Dual: Redis (si disponible) + InMemory fallback
- Algoritmo: sliding window por bloque de tiempo

| Endpoint | Límite | Ventana | Protección |
|----------|--------|---------|------------|
| Login | 5 req | 60s | Por IP |
| Login failed | 3 req | 900s | Por username+IP (brute-force) |
| Register | 2 req | 600s | Por IP |
| Password change | 3 req | 300s | Por IP |
| Ingest | 5 req | 60s | Por IP |
| Default | 60 req | 60s | Por IP |

**Brute-force protection:**
- `check_login_failed_limit()`: Bloquea tras 3 intentos fallidos (15min window)
- `record_failure()`: Registra cada intento fallido
- Audit log: Todos los intentos fallidos se registran en `audit_logs`

### Seguridad de contraseñas
- bcrypt con salts
- Verificación con `checkpw()`

### WebSockets (v1.1 Mejorado)
- Autenticación vía token JWT en query params
- **Verificación de roles** con `ws_auth.py`
- Códigos de cierre: 4001 (token requerido/inválido), 4003 (permisos insuficientes)
- Dos endpoints: `/ws` (general) y `/c2/ws` (COP)

### Security Headers (v1.1)
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 0`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`
- HSTS (solo producción): `max-age=31536000; includeSubDomains; preload`
- CSP (solo producción): `default-src 'self'; script-src 'self'; ...`

### Endpoints públicos
- `GET /health`, `GET /health/detailed`, `GET /health/ready`
- `POST /auth/register`, `POST /auth/login`
- Rutas de fuentes externas (proxy)

---

## 9. CI/CD Y DEVOPS

### Pipeline GitHub Actions

**Archivo:** `.github/workflows/ci.yml`

**Triggers:**
- Push a `main` o `develop`
- Pull request a `main`

**Jobs:**

| Job | Descripción | Dependencias |
|-----|-------------|--------------|
| `backend-lint` | ruff check + ruff format + mypy | - |
| `backend-test` | pytest con PostgreSQL + Redis services | backend-lint |
| `frontend-lint` | eslint + TypeScript check + build | - |
| `docker-build` | Build imágenes backend + frontend con BuildX cache | backend-test, frontend-lint |
| `integration-test` | Docker Compose completo + health checks + ingest demo | backend-test, frontend-lint |

**Servicios en CI:**
- PostgreSQL 15 (pgvector): puerto 5432
- Redis 7: puerto 6379
- Variables de entorno para testing (sin Kafka - se omiten tests de streaming)

**Caché:**
- pip cache para Python
- npm cache para Node.js
- Docker BuildX cache (GHA backend)

### Docker Compose

| Servicio | Imagen | Puertos | Dependencias |
|----------|--------|---------|--------------|
| `db` | postgres:15 | 5433:5432 | - |
| `redis` | redis:7 | 6379:6379 | - |
| `zookeeper` | cp-zookeeper:7.5.0 | 2181 | - |
| `kafka` | cp-kafka:7.5.0 | 9092, 9093 | zookeeper |
| `backend` | build: ./backend | 8001:8000 | db, redis, kafka |
| `frontend` | build: ./frontend | 3000:3000 | backend |

### Backend Dockerfile (v1.1 Consolidado)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y gcc g++ build-essential libffi-dev curl
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    python -m spacy download es_core_news_sm
COPY . .
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Cambios v1.1:**
- Consolidado de 3 archivos requirements a 1 solo (`requirements.txt`)
- Todas las dependencias con versiones pinned para reproducibilidad
- Healthcheck integrado en el Dockerfile

---

## 10. PRUEBAS

### Backend Tests (28 archivos)

Estructura: tests raíz + subdirectorios `core/`, `routes/`, `services/` y `utils/`.

| Archivo | Descripción |
|---------|-------------|
| `conftest.py` | Fixtures: mock_db, mock_user, client, auth_client, db_session (real DB), auth_headers |
| `test_config.py` | Validación de settings, thresholds, pool |
| `test_auth.py` | Hashing, JWT, jerarquía de roles, salting |
| `test_nlp_service.py` | Keywords, clasificación, normalización de ubicaciones |
| `test_risk_engine.py` | Clasificación, señales individuales, cálculo, alertas |
| `test_risk_unified.py`, `test_aggregator.py`, `test_aggregator_unified.py` | Motor de riesgo unificado y agregación de señales |
| `test_correlation_unified.py` | Correlación multi-señal unificada |
| `test_classifier_trainer.py`, `test_event_classifier.py` | Entrenamiento y clasificación de eventos |
| `test_text_cleaner.py`, `test_vector_utils.py` | Utilidades de texto y vectores |
| `test_e2e.py` | End-to-end: health, auth, NLP, ingest, streaming, alerts |
| `test_integration.py` | Event CRUD, User CRUD, health endpoints, auth flow con DB real |
| `test_rag_service.py` | Parsing embeddings, format context, cosine similarity, RAG query |
| `core/test_cached.py`, `core/test_rate_limiter.py` | Decorador de caché y rate limiter |
| `routes/test_alerts.py`, `routes/test_auth.py`, `routes/test_cop.py`, `routes/test_events.py`, `routes/test_health.py`, `routes/test_kpis.py` | Pruebas por router |
| `services/test_embedding_service.py`, `services/test_spike_detector.py`, `services/test_websocket_manager.py` | Pruebas de servicios |
| `utils/test_coords.py`, `utils/test_time_utils.py` | Utilidades de coordenadas y tiempo |

### Cobertura de pruebas
- Autenticación y autorización
- Procesamiento NLP
- Motor de riesgo (señales, agregación, clasificación, alertas)
- Utilidades (texto, vectores, coordenadas, tiempo)
- Integración end-to-end vía HTTP
- Integración con PostgreSQL real
- Servicio RAG con mocks
- Caché y rate limiter

### Ejecución de tests

```bash
# Todos los tests (mock-based)
cd backend && pytest tests/ -v

# Solo integration tests (requiere PostgreSQL real)
cd backend && pytest tests/test_integration.py -v -m integration

# Con coverage
cd backend && pytest tests/ -v --cov=app --cov-report=html

# Frontend lint
cd frontend && npm run lint
```

---

## 11. SCRIPTS DE UTILIDAD

| Script | Propósito |
|--------|-----------|
| `backend/add_100_events.py` | Inserta 100 eventos demo (60% Lima, 40% otras ciudades) |
| `backend/seed_c2_data.py` | Población inicial: 19 activos críticos, 8 unidades, 4 geocercas, 4 rutas, 14 capas |
| `backend/update_coords.py` | Actualiza coordenadas lat/lng de eventos existentes |
| `backend/migrate.py` | Migración de esquema DB (tablas C2, external_events, columnas nuevas) |
| `backend/scripts/preseed_tiles.py` | **v1.2:** precarga reanudable del caché de tiles (Lima/Perú, multi-estilo, multihilo) |
| `backend/scripts/import_critical_assets.py` | **v1.2:** importa activos críticos desde TSV (idempotente por nombre+coordenadas) |
| `backend/data/activos_criticos_lima.tsv` | **v1.2:** dataset de activos críticos de Lima para el importador |
| `run.sh` | Script integral de despliegue (385 líneas): verifica dependencias, inicia Docker, crea topics Kafka, instala dependencias Python/Node, inicia backend y frontend |

### Migraciones (Alembic)

| Revisión | Descripción |
|----------|-------------|
| `71175197a3d9` | Esquema inicial |
| `fd8e2c1a4b5f` | Tabla `uploaded_files` |
| `a3f9b2c1d7e4` | **v1.2:** soft delete (`deleted_at`) y `updated_at` en recursos COP, alertas y grupos de correlación |
| `b7c4e1a9d2f6` | **v1.2:** soft delete en `cop_incidents` y `cop_critical_assets` |

---

## 12. DIAGRAMA DE ARQUITECTURA

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            USUARIOS                                     │
│                    (Browser / API Clients / WebSocket)                   │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────────────────┐
│                        FRONTEND (React 19)                              │
│  Port: 3000 | Vite Dev Server | Tailwind CSS 4 | Leaflet | Recharts    │
│                                                                         │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐ │
│  │   Auth   │ │   COP    │ │ Riesgo   │ │  SITREP  │ │ Fuentes Ext. │ │
│  │  Store   │ │  Store   │ │  Store   │ │  Store   │ │   Stores     │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────┬───────┘ │
│       └────────────┴────────────┴────────────┴──────────────┘         │
│                           │ HTTP (proxy /api)                          │
│                           │ WebSocket (ws://)                          │
└───────────────────────────┼────────────────────────────────────────────┘
                            │
┌───────────────────────────┼────────────────────────────────────────────┐
│                    BACKEND (FastAPI - uvicorn)                          │
│  Port: 8000/8001 | Python 3.12 | 30 routers | 28 services              │
│                                                                         │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │                      PIPELINE KAFKA                              │   │
│  │  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────┐ │   │
│  │  │Ingestion │──▶│   NLP    │──▶│  Event   │──▶│    Risk      │ │   │
│  │  │ Service  │   │ Consumer │   │ Consumer │   │  Consumer    │ │   │
│  │  └──────────┘   └──────────┘   └──────────┘   └──────────────┘ │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│                                                                         │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────────┐    │
│  │  Auth/JWT   │ │  NLP/Geo    │ │   Riesgo    │ │  Correlación  │    │
│  └─────────────┘ └─────────────┘ └─────────────┘ └───────────────┘    │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌───────────────┐    │
│  │    COP      │ │   SITREP    │ │   Scrapers  │ │  WebSocket    │    │
│  └─────────────┘ └─────────────┘ └─────────────┘ └───────────────┘    │
└───────────────────────────┬────────────────────────────────────────────┘
                            │
┌───────────────────────────┼────────────────────────────────────────────┐
│                    INFRAESTRUCTURA DOCKER                              │
│                                                                         │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌──────────────────┐ │
│  │PostgreSQL  │  │   Redis    │  │   Kafka    │  │    Zookeeper     │ │
│  │ 15 + vec   │  │     7      │  │   7.5.0    │  │     7.5.0        │ │
│  │ Port: 5433 │  │ Port: 6379 │  │Port:9092/3│  │   Port: 2181     │ │
│  └────────────┘  └────────────┘  └────────────┘  └──────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 13. MÉTRICAS DEL PROYECTO

### Backend

| Métrica | Valor |
|---------|-------|
| Archivos Python | 120 |
| Líneas de código backend | ~14,300 |
| Modelos ORM | 30+ (Event, Alert, User, COP 12 tablas, C2 Graph 6 tablas, SITREP 6 tablas) |
| Routers FastAPI | 30 |
| Schemas Pydantic | 30+ (9 archivos) |
| Servicios | 28 módulos (+ subpaquetes risk, risk_engine, correlation, streaming) |
| Tests | 28 archivos (unit, integración, rutas, servicios) |
| Dependencias Python | 37 (requirements.txt consolidado) |
| Migraciones Alembic | 4 versiones |
| WebSocket endpoints | 3 (/ws, /c2/ws, /c2/cop/ws/{id}) |

### Frontend

| Métrica | Valor |
|---------|-------|
| Archivos TypeScript/TSX | 94 |
| Líneas de código frontend | ~12,800 |
| Stores Zustand | 8 |
| API Services | 10 |
| Páginas/Componentes | 20 rutas + 23 componentes COP + 5 componentes de mapa + genéricos |
| Tipos TypeScript | 13 archivos |
| Dependencias Node | 13 producción + 12 desarrollo |

### Infraestructura

| Métrica | Valor |
|---------|-------|
| Servicios Docker | 6 |
| Topics Kafka | 5 |
| Tablas PostgreSQL | 30+ |
| Endpoints API | 110+ |
| Basemaps de mapa | 4 (satélite, calles, topográfico, oscuro) |

### Cobertura funcional

| Área | Estado |
|------|--------|
| Autenticación JWT | Implementado |
| Roles y permisos | Implementado (3 roles) |
| Auditoría | Implementado |
| Rate limiting | Implementado (Redis + InMemory, brute-force protection) |
| Pipeline Kafka | Implementado (3 consumidores) |
| NLP español | Implementado (spaCy) |
| Embeddings ML | Implementado (384d) |
| Correlación multi-señal | Implementado (9 señales) |
| Detección de picos | Implementado (ventana temporal) |
| Motor de riesgo v1/v2 | Implementado (21/10 señales) |
| COP completo | Implementado (12 modelos) |
| **Soft delete / restaurar** | **Implementado (v1.2)** |
| **CRUD de recursos COP (rutas, alertas, recomendaciones, correlación)** | **Implementado (v1.2)** |
| **Proxy de tiles + basemaps conmutables** | **Implementado (v1.2)** |
| **Caché de fuentes externas (Redis + lock)** | **Implementado (v1.2)** |
| SITREP automatizado | Implementado |
| WebSocket en tiempo real | Implementado (con verificación de roles) |
| Mapas interactivos (Leaflet + React Router 7) | Implementado |
| Mapa de calor | Implementado |
| Geocercas | Implementado |
| Scrapers externos | Implementado (7 fuentes) |
| **RAG Agent** | **Implementado (v1.1)** |
| **CI/CD Pipeline** | **Implementado (v1.1)** |
| **Brute-force protection** | **Implementado (v1.1)** |
| Pruebas unitarias | Implementado |
| Pruebas E2E | Implementado |
| **Pruebas integración DB** | **Implementado (v1.1)** |
| Docker Compose | Implementado |
| Dashboard KPIs | Implementado |
| Dark/Light theme | Implementado |
| Refresh tokens | Implementado |

---

## 14. MEJORAS v1.2 (Octubre 2026)

### Borrado lógico y CRUD de recursos
- **Soft delete universal**: `deleted_at` + `updated_at` en recursos COP (`own_units`, `operational_tasks`, `decision_recommendations`, `route_impacts`), `alerts`, `c2_correlation_groups`, `cop_incidents` y `cop_critical_assets`.
- **Restauración**: endpoint `POST /{id}/restore` y UI con checkbox "Ver eliminados" en Resources, Tasks y las páginas de recursos COP.
- **Preservación de historial**: `delete_incident` ya no ejecuta DELETE físico (evita la cascada que borraba `incident_updates`/`evidence`/`sources`).
- **CRUD JSON de tareas**: `/c2/tasks` migrado de query params a body JSON; se centraliza en `cop.py`/`cop_service` y sincroniza el estado de la unidad asignada.
- **Nuevas páginas CRUD genéricas**: `CopResourcePage` + `CopResourcePages` (Impactos de Ruta, Alertas, Recomendaciones, Grupos de Correlación).
- **`RouteImpact.incident_id` nullable**: permite impactos sin incidente asociado.

### Mapas y rendimiento
- **Proxy de tiles con caché en disco** (`/tiles/`): ~350 ms → ~1 ms por tile; whitelist de estilos, lock por tile y estadísticas de caché.
- **Basemaps conmutables** (satélite, calles, topográfico, oscuro) con rótulos superpuestos y preferencia persistida (`BasemapSwitcher`, `BaseTiles`, `basemaps.ts`).
- **`FitBoundsOnce`**: el encuadre del mapa ya no se resetea en cada ciclo de polling.
- **`MAP_PERF`**: `preferCanvas`, sin fade de tiles, rótulos diferidos (`updateWhenIdle`), `MapResizer` agrupado por rAF.
- **`scripts/preseed_tiles.py`**: precarga reanudable del caché de tiles.

### Caché de fuentes externas
- **`RedisCache.cached_json()`**: cache-aside con TTL 300 s y lock `SET NX` (anti-estampida).
- Fetchers compartidos en `routes/mapa.py` reutilizados por el dashboard (`fetch_*_raw`), evitando scraping duplicado.
- `/bomberos/incidents?refresh=true` fuerza la actualización.

### Seguridad
- **`auth.register`**: fuerza siempre el rol `viewer` (no acepta el rol del cliente; cierra una vía de auto-escalada).
- Los apartados de seguridad de v1.1 (JWT, rate limiting, brute-force, security headers, WebSocket auth) se mantienen.

### Datos / importación
- **`scripts/import_critical_assets.py`** + `data/activos_criticos_lima.tsv`: importación idempotente de activos críticos (nombre+coordenadas, validación de rangos).
- **Miniaturas de archivos**: `GET /files/{id}/download?variant=thumb` y `FileOut.from_orm_file` con URLs calculadas.

### Frontend
- Migración a **React Router 7** (rutas nombradas, `lazy` + `Suspense`, `ErrorBoundary`).
- 4 rutas nuevas: `/route-impacts`, `/alerts`, `/recommendations`, `/correlation-groups`.
- Feedback de error en `useCopStore` (`deleteIncident`/`restoreIncident`) y `clearError`.

---

## 15. AUDITORÍA QA Y DEUDA TÉCNICA

El archivo `QA_AUDIT_REPORT.md` (13/08/2026) documenta una auditoría del frontend + integración con el backend: **44 hallazgos (0 CRITICAL, 9 HIGH, 20 MEDIUM, 11 LOW, 4 INFO)** y un score global de **~51/100 ("no apto para producción")**.

### Hallazgos clave aún vigentes (a verificar antes de desplegar)
- **SEC-01 (HIGH)**: `CORS_ORIGINS=*` con `allow_credentials=true` en dev; `validate_production()` lo bloquea en producción, pero no debe desplegarse con `ENV=development`.
- **SEC-02 (HIGH)**: tokens JWT en `localStorage` (access 24 h + refresh 168 h) sin rotación ni revocación real.
- **FUN-07 (HIGH)**: "Descargar PDF" del SITREP entrega `text/plain` (`.txt`).
- **AI-01 (MEDIUM)**: el endpoint RAG `/ai/query` no tiene UI consumidora.
- **PERF-01 (HIGH)**: búsqueda sin debounce en Noticias/Militares (1–2 requests por tecla).
- **ST-01/ST-02 (HIGH)**: estados de error vacíos/engañosos en varias páginas de fuentes y en el mapa de delitos.
- **FUN-01 (HIGH)**: `ConfigPage` era 100 % mock (verificar estado actual).

### Áreas ya atendidas en v1.2
- Feedback de errores de borrado/restauración (`useCopStore`, páginas CRUD).
- Encuadre de mapa estable (`FitBoundsOnce`) — mitiga la pérdida de zoom por polling.
- Rendimiento de mapas (`MAP_PERF`) y tiles servidos desde caché local.
- Reutilización de scraping con caché (reduce saturación del backend).
- `datacrim.service.ts` mantiene `getStats()` apuntando a `/datacrim/stats` (404, código muerto — pendiente).

> La auditoría es una **foto de agosto 2026**; parte del código evaluado (páginas de fuentes, COP, mapa) cambió después. Se recomienda re-ejecutarla tras la migración a React Router 7 y el soft delete.

---

*Documento generado automáticamente a partir del análisis completo del código fuente.*  
*OSINT Intel — Plataforma de Inteligencia de Fuentes Abiertas para Perú*
