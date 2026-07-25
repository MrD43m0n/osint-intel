# INFORME TÉCNICO — OSINT INTEL

> **Plataforma de Inteligencia de Fuentes Abiertas (OSINT)**  
> Monitoreo, análisis y gestión de incidentes en Perú  
> **Versión:** 1.1.0 | **Última actualización:** Julio 2026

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
   - 4.13 Utilidades
5. [FRONTEND (React/TypeScript)](#5-frontend-reacttypescript)
   - 5.1 Estructura General
   - 5.2 Gestión de Estado (Zustand)
   - 5.3 Servicios/APIs
   - 5.4 Componentes y Páginas
   - 5.5 Sistema COP - Componentes de Mapa
6. [INFRAESTRUCTURA DOCKER](#6-infraestructura-docker)
7. [PIPELINE DE PROCESAMIENTO](#7-pipeline-de-procesamiento)
8. [SEGURIDAD Y AUTENTICACIÓN](#8-seguridad-y-autenticación)
9. [CI/CD Y DEVOPS](#9-cicd-y-devops)
10. [PRUEBAS](#10-pruebas)
11. [SCRIPTS DE UTILIDAD](#11-scripts-de-utilidad)
12. [DIAGRAMA DE ARQUITECTURA](#12-diagrama-de-arquitectura)
13. [MÉTRICAS DEL PROYECTO](#13-métricas-del-proyecto)
14. [MEJORAS v1.1](#14-mejoras-v11)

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
- **SITREP**: Generación automatizada de informes de situación con distribución de riesgo
- **RAG Agent**: Consultas en lenguaje natural sobre datos OSINT usando búsqueda semántica con pgvector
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
│  │  (27)    │ │  (25+)   │ │  (13)    │ │  (12)    │ │  (9)     │ │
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

### Frontend (TypeScript/React)

| Tecnología | Versión | Propósito |
|------------|---------|-----------|
| React | 19.2.5 | UI Framework |
| TypeScript | 5.4.5 | Tipado estático |
| Vite | 8.0+ | Build tool |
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

#### Modelos COP Adicionales (8 tablas)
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
| `cop.py` | `IncidentCreate/Update`, `OperationalLayerCreate/Update`, `CriticalAssetCreate/Update`, `OwnUnitCreate/Update`, `GeofenceCreate/Update`, `SnapshotResponse`, etc. |
| `sitrep.py` | `SitrepCreate`, `SitrepResponse`, `Source`, `Watchlist`, `AlertRule`, `OperatorAction` |
| `c2_enhanced.py` | Schemas para risk assessment, correlation, campaigns, entity graph, hotzones, timelines, decision logs |

---

### 4.4 Rutas/Endpoints (28 routers)

| Router | Endpoints | Propósito |
|--------|-----------|-----------|
| `health` | `GET /health` | Health check del sistema |
| `auth` | `POST /auth/register`, `POST /auth/login`, `GET /auth/check`, `GET /auth/users` | Autenticación |
| `users` | CRUD `/users/*` | Gestión de usuarios (admin) |
| `audit` | `GET /audit/logs` | Logs de auditoría |
| `events` | CRUD `/events/*`, búsqueda, filtros geo | Gestión de eventos |
| `alerts` | `GET /alerts` (todas/activas) | Alertas |
| `raw_items` | CRUD, `POST /raw-items/ingest-demo`, `POST /raw-items/ingest-stream`, `GET /raw-items/alerts/realtime`, `GET /raw-items/events/{id}/risk` | Items crudos |
| `nlp` | `POST /nlp/analyze`, `POST /nlp/sentiment` | Análisis NLP |
| `kpis` | `GET /kpis` | KPIs del dashboard |
| `dashboard` | `GET /dashboard` | Datos completos del dashboard |
| `mapa` | `GET /mapa/events` | Eventos georreferenciados |
| `activity` | `GET /activity` | Feed de actividad reciente |
| `event_types` | `GET /event-types` | Agregación por tipo |
| `sources` | `GET /sources` | Estadísticas de fuentes |
| `entities` | `GET /entities` | Extracción de entidades |
| `bomberos` | `GET /bomberos/incidents` | Scraper Bomberos Perú |
| `sismos` | `GET /sismos/reportes` | IGP Sismos |
| `cnat` | `GET /cnat/eventos` | DHN Tsunamis |
| `sutran` | `GET /sutran/alertas` | SUTRAN Tráfico |
| `noticias` | `GET /noticias` | Google News RSS |
| `militares` | `GET /militares` | Noticias militares |
| `datacrim` | `GET /datacrim/*` | INEI Datacrim crimen |
| `cop` | CRUD `/cop/*` (incidents, layers, units, assets, geofences, routes, kpis, snapshots, timeline) | COP completo |
| `sitrep` | CRUD `/sitrep/*` (reports, sources, watchlists, alert-rules, actions) | SITREP |
| `c2_enhanced` | `/c2/*` (risk-assessment, correlation, campaigns, entity-graph, hotzones, timeline, decisions) | C2 avanzado |
| `ai` | `POST /ai/query`, `GET /ai/suggestions` | RAG Agent: consultas en lenguaje natural |
| `ml` | `GET /ml/*` | Estado de modelos ML |
| `files` | `POST/GET /files/*` | Upload/download de archivos |

---

### 4.5 Servicios (25+ módulos)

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

#### `cop_service.py` — Servicio central COP (583 líneas)

**Gestión de incidentes:**
- CRUD completo (crear, actualizar, confirmar, descartar, cerrar, eliminar)
- Filtros por tipo, severidad, estado, región, búsqueda, rango temporal
- Ordenamiento por severidad (crítico primero)
- KPIs en tiempo real: incidentes activos, alertas críticas, eventos última hora, rutas afectadas, recursos disponibles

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

### 4.13 Utilidades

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
├── App.tsx                     # Root component (ruteo por estado, theme toggle)
├── index.css                   # Tailwind v4, custom properties, Leaflet overrides
├── utils/
│   ├── api.ts                  # API_BASE, ApiClient, authHeaders, token refresh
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
│   ├── useCopStore.ts          # COP completo
│   ├── useDelitoStore.ts       # Datos crimen
│   ├── useRiskStore.ts         # Riesgo, hotzones, campañas
│   ├── useWebSocketStore.ts    # WebSocket auto-reconnect
│   ├── useResourceStore.ts     # Recursos CRUD
│   ├── useSitrepStore.ts       # SITREP
│   └── useStore.ts             # Hook genérico
├── services/                   # 8 API clients
│   ├── c2.service.ts           # COP API
│   ├── risk.service.ts         # Riesgo/correlación
│   ├── resources.service.ts    # Recursos
│   ├── layerData.service.ts    # Capas
│   ├── datacrim.service.ts     # Datacrim INEI
│   ├── sitrep.service.ts       # SITREP
│   ├── importToCop.ts          # Importación a COP
│   └── tasks.service.ts        # Tareas
├── components/
│   ├── ProtectedRoute.tsx      # Guard de autenticación
│   ├── header/Header.tsx       # Navbar superior
│   ├── sidebar/Sidebar.tsx     # Navegación lateral
│   ├── ui/ConfirmModal.tsx     # Modal de confirmación
│   ├── map/CrimeHeatmap.tsx    # Mapa de calor crimen
│   ├── map/DelitoMap.tsx       # Mapa de delitos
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
└── pages/                      # 4 páginas adicionales
    ├── SitrepPage.tsx
    ├── RiskAnalyticsPage.tsx
    ├── ResourcesPage.tsx
    └── TasksPage.tsx
```

### 5.2 Gestión de Estado (Zustand)

| Store | Estado | Acciones |
|-------|--------|----------|
| `useAuthStore` | token, user, loading | login, logout, checkAuth, refreshAuth |
| `useCopStore` | incidents, layers, resources, assets, geofences, routes, kpis, timeline, recommendations | CRUD completo + fetch |
| `useDelitoStore` | crimes, filters, pagination, heatmap | fetch with filters |
| `useRiskStore` | risk evaluation, hotzones, campaigns, correlations | evaluate, detect campaigns |
| `useWebSocketStore` | socket, connected, reconnect | connect, disconnect, dispatch events |
| `useResourceStore` | resources (personnel, vehicles, equipment) | CRUD |
| `useSitrepStore` | reports, loading | generate, list, preview |
| `useStore` | Generic reactive state slices | - |

### 5.3 Servicios/APIs

**`utils/api.ts`**: Cliente HTTP base con:
- `API_BASE` desde variable de entorno
- `authHeaders()`: Inyección de token JWT
- `apiFetch()`: Fetch wrapper con refresh automático en 401
- `ApiClient` class: get/post/patch/delete/upload/download

**Services específicos** (todos usan `ApiClient`):
- `c2.service.ts`: Endpoints COP (/cop/*)
- `risk.service.ts`: Evaluación de riesgo, hotzones, campañas
- `sitrep.service.ts`: Generación y listado de SITREP
- `resources.service.ts`: CRUD de recursos
- `tasks.service.ts`: CRUD de tareas
- `datacrim.service.ts`: Datos INEI
- `layerData.service.ts`: Datos de capas
- `importToCop.ts`: Importación de fuentes externas a COP

### 5.4 Componentes y Páginas

**App.tsx**: Componente raíz con:
- Ruteo por estado (sin React Router) mediante `pageMap`
- 16 páginas registradas: config, profile, users, audit, cop, sitrep, risk, resources, tasks, mapadelito, bomberos, sutran, sismos, noticias, militares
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
| **ResourcesPage** | Gestión de recursos con tabla, CRUD, asignación |
| **TasksPage** | Kanban de tareas operacionales |
| **LoginPage** | Formulario de autenticación |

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

### Backend Tests (11 archivos)

| Archivo | Pruebas | Descripción |
|---------|---------|-------------|
| `conftest.py` | - | Fixtures: mock_db, mock_user, client, auth_client, db_session (real DB), auth_headers |
| `test_config.py` | 4 | Validación de settings, thresholds, pool |
| `test_auth.py` | 6 | Hashing, JWT, jerarquía de roles, salting |
| `test_nlp_service.py` | 8 | Keywords, clasificación, normalización de ubicaciones |
| `test_risk_engine.py` | 10 | Clasificación, señales individuales, cálculo, alertas |
| `test_aggregator.py` | 5 | Pesos, cero, máximo, parcial, mixto |
| `test_text_cleaner.py` | 7 | HTML, español, whitespace, summary |
| `test_vector_utils.py` | 3 | Roundtrip vector-JSON, empty, null |
| `test_e2e.py` | 8 | End-to-end: health, auth, NLP, ingest, streaming, alerts |
| **`test_integration.py`** (NUEVO) | 6 | Event CRUD, User CRUD, health endpoints, auth flow con DB real |
| **`test_rag_service.py`** (NUEVO) | 12 | Parsing embeddings, format context, cosine similarity, RAG query |

### Cobertura de pruebas
- Autenticación y autorización
- Procesamiento NLP
- Motor de riesgo (señales, agregación, clasificación, alertas)
- Utilidades (texto, vectores)
- Integración end-to-end vía HTTP
- **NUEVO**: Integración con PostgreSQL real
- **NUEVO**: Servicio RAG con mocks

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
| `run.sh` | Script integral de despliegue (385 líneas): verifica dependencias, inicia Docker, crea topics Kafka, instala dependencias Python/Node, inicia backend y frontend |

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
│  Port: 8000/8001 | Python 3.12 | 25 routers | 25+ services             │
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
| Archivos Python | 117 |
| Líneas de código backend | ~12,500+ |
| Modelos ORM | 30+ (Event, Alert, User, COP 12 tablas, C2 Graph 6 tablas, SITREP 6 tablas) |
| Routers FastAPI | 28 |
| Schemas Pydantic | 30+ |
| Servicios | 32+ |
| Tests | 11 archivos, 70+ tests |
| Dependencias Python | 37 (requirements.txt consolidado) |
| WebSocket endpoints | 3 (/ws, /c2/ws, /c2/cop/ws/{id}) |

### Frontend

| Métrica | Valor |
|---------|-------|
| Archivos TypeScript/TSX | 75 |
| Líneas de código frontend | ~8,000+ |
| Stores Zustand | 8 |
| API Services | 8 |
| Páginas/Componentes | 16 páginas + 23 componentes COP + 6 componentes generales |
| Tipos TypeScript | 13 archivos |
| Dependencias Node | 14 producción + 9 desarrollo |

### Infraestructura

| Métrica | Valor |
|---------|-------|
| Servicios Docker | 6 |
| Topics Kafka | 5 |
| Tablas PostgreSQL | 30+ |
| Endpoints API | 100+ |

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
| SITREP automatizado | Implementado |
| WebSocket en tiempo real | Implementado (con verificación de roles) |
| Mapas interactivos (Leaflet) | Implementado |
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

## 14. MEJORAS v1.1 (Julio 2026)

### Bug Fixes
- **Typo `undero_review`**: Corregido en `status.py:18` y `c2_enhanced.py:484` → `under_review`
- **`@cached` async**: Decorador ahora detecta funciones async con `inspect.iscoroutinefunction()` y genera wrappers separados
- **Dockerfile**: Consolidado de 3 archivos requirements (`base`, `ml`, `main`) a 1 solo con versiones pinned
- **`.coveragerc`**: Eliminadas referencias a archivos inexistentes (`rate_limit.py`, `cop_engine/`)

### Seguridad
- **`ws_auth.py`**: Nuevo módulo para autenticación WebSocket con verificación de roles
- **Rate limiting reforzado**: Login 5/60s, Register 2/600s, Password 3/300s
- **Brute-force protection**: Tracking por username+IP con bloqueo tras 3 fallos (15min)
- **Security headers**: HSTS, CSP, X-Frame-Options en producción
- **Audit logging**: Intentos de login fallidos registrados

### CI/CD
- **`.github/workflows/ci.yml`**: Pipeline completo con 5 jobs
- **Backend**: ruff lint + mypy + pytest con PostgreSQL/Redis services
- **Frontend**: eslint + TypeScript check + build
- **Docker Build**: BuildX con cache de capas (GHA backend)
- **Integration tests**: Docker Compose completo + health checks

### AI / RAG Agent
- **`rag_service.py`**: Búsqueda semántica con pgvector + fallback cosine similarity
- **`routes/ai.py`**: `POST /ai/query` y `GET /ai/suggestions`
- **Filtros**: Ubicación (ILIKE) y nivel mínimo de riesgo
- **Respuesta**: Formateada para LLM o respuesta basada en reglas

### Testing
- **`test_integration.py`**: Tests con DB real (Event, User, Health, Auth)
- **`test_rag_service.py`**: 12 tests del servicio RAG
- **`conftest.py`**: Fixtures para DB real + auth headers

### Código Limpio
- Eliminado `rate_limit.py` (deprecated re-export)
- Eliminado `cop_engine/` (directorio vacío)
- Consolidado `requirements.txt` (3 archivos → 1)

---

*Documento generado automáticamente a partir del análisis completo del código fuente.*  
*OSINT Intel — Plataforma de Inteligencia de Fuentes Abiertas para Perú*
