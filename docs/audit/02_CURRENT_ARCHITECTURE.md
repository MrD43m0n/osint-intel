# Arquitectura Actual — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Tipo** | Arquitectura monolítica modular ( FastAPI ) con pipeline asíncrono (Kafka) |
| **Patrón** | MVC + Event-Driven para procesamiento pesado |
| **Estado** | Single-node, sin HA, despliegue via Docker Compose |

---

## 1. Diagrama de arquitectura (texto)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          CAPA DE PRESENTACIÓN                          │
│                                                                         │
│   ┌──────────────────────────────────────────────────────────────────┐  │
│   │                      React 19 (SPA)                              │  │
│   │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────────┐  │  │
│   │  │Dashboard │ │ Eventos  │ │  Mapa    │ │  SITREP / C2      │  │  │
│   │  └──────────┘ └──────────┘ └──────────┘ └───────────────────┘  │  │
│   └──────────────────────────┬───────────────────────────────────────┘  │
│                              │ HTTPS (JSON API)                         │
├──────────────────────────────┼──────────────────────────────────────────┤
│                          CAPA DE API                                    │
│                              │                                          │
│   ┌──────────────────────────▼───────────────────────────────────────┐  │
│   │                    FastAPI Backend                                │  │
│   │                                                                   │  │
│   │  ┌─────────────────────────────────────────────────────────┐    │  │
│   │  │              MIDDLEWARE CHAIN                            │    │  │
│   │  │                                                         │    │  │
│   │  │  rate_limit → correlation_id → metrics → security_headers│    │  │
│   │  └─────────────────────────────────────────────────────────┘    │  │
│   │                                                                   │  │
│   │  ┌─────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐ ┌─────────┐ │  │
│   │  │  Auth   │ │Dashboard │ │Eventos │ │  Riesgo  │ │  Mapa   │ │  │
│   │  │(JWT/HMAC)│ │  KPIs    │ │ CRUD   │ │ Engine   │ │ Geosp.  │ │  │
│   │  └─────────┘ └──────────┘ └────────┘ └──────────┘ └─────────┘ │  │
│   │                                                                   │  │
│   │  ┌─────────┐ ┌──────────┐ ┌────────┐ ┌──────────┐ ┌─────────┐ │  │
│   │  │  COP    │ │ C2 Enh.  │ │ SITREP │ │  Admin   │ │ Threat  │ │  │
│   │  │ Ops Ctr │ │ Incident │ │Reports │ │ Users/Cfg│ │ Matrix  │ │  │
│   │  └─────────┘ └──────────┘ └────────┘ └──────────┘ └─────────┘ │  │
│   │                                                                   │  │
│   │  ┌─────────────────────────────────────────────────────────┐    │  │
│   │  │                   Health Checks                         │    │  │
│   │  │  /health/live   /health/ready   /health (detallado)    │    │  │
│   │  └─────────────────────────────────────────────────────────┘    │  │
│   └───────────┬──────────────────────────────────┬───────────────────┘  │
│               │                                  │                      │
├───────────────┼──────────────────────────────────┼──────────────────────┤
│               │       CAPA DE SERVICIOS          │                      │
│               │                                  │                      │
│  ┌────────────▼──────────┐        ┌──────────────▼──────────────────┐  │
│  │   Ingestion Service   │        │         NLP Pipeline            │  │
│  │   (RSS, APIs, Web)    │        │   spaCy + sentence-transformers │  │
│  │   Intervalo: 15min    │        │   NER, Sentiment, Embeddings   │  │
│  └────────────┬──────────┘        └──────────────┬──────────────────┘  │
│               │                                  │                      │
├───────────────┼──────────────────────────────────┼──────────────────────┤
│               │      CAPA DE DATOS / MESSENGER   │                      │
│               │                                  │                      │
│  ┌────────────▼──────────────────────────────────▼───────────────────┐  │
│  │                    Apache Kafka 7.5 (single broker)               │  │
│  │                                                                   │  │
│  │  Topics:                                                          │  │
│  │  ┌────────────┐   ┌────────────┐   ┌─────────────┐              │  │
│  │  │ raw_items  │──▶│ nlp_results│──▶│event_results│              │  │
│  │  └────────────┘   └────────────┘   └──────┬──────┘              │  │
│  │                                            │                      │  │
│  │                                    ┌───────▼──────┐              │  │
│  │                                    │ risk_results  │              │  │
│  │                                    └──────────────┘              │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                         │
├─────────────────────────────────────────────────────────────────────────┤
│                          CAPA DE ALMACENAMIENTO                         │
│                                                                         │
│  ┌──────────────────┐  ┌──────────────────┐  ┌────────────────────┐   │
│  │  PostgreSQL 15   │  │     Redis 7      │  │   Zookeeper        │   │
│  │  + pgvector      │  │  Cache + Rate    │  │   (Kafka coordinator│   │
│  │  Principal DB    │  │  Limiting + Ses. │  │                    │   │
│  └──────────────────┘  └──────────────────┘  └────────────────────┘   │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Flujo de datos del pipeline

### 2.1 Flujo principal (ingestión → visualización)

```
                    ┌─────────────┐
                    │  Fuentes    │
                    │  externas   │
                    │ (RSS, APIs) │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │  Ingestion  │  Cada 15min (configurable)
                    │  Service    │  Extrae, valida, publica
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ Kafka       │  Topic: raw_items
                    │ (broker)    │
                    └──────┬──────┘
                           │
              ┌────────────▼────────────┐
              │     NLP Consumer        │  spaCy tokenización + NER
              │  (streaming worker)     │  sentence-transformers embeddings
              └────────────┬────────────┘
                           │
                    ┌──────▼──────┐
                    │ Kafka       │  Topic: nlp_results
                    └──────┬──────┘
                           │
              ┌────────────▼────────────┐
              │    Event Consumer       │  Creación/actualización de eventos
              │  (streaming worker)     │  Deduplicación por content hash
              └────────────┬────────────┘
                           │
                    ┌──────▼──────┐
                    │ Kafka       │  Topic: event_results
                    └──────┬──────┘
                           │
              ┌────────────▼────────────┐
              │    Risk Consumer        │  Motor v2.3.0: scoring, reglas
              │  (streaming worker)     │  Detección de picos, similitud
              └────────────┬────────────┘
                           │
                    ┌──────▼──────┐
                    │ Kafka       │  Topic: risk_results
                    └──────┬──────┘
                           │
              ┌────────────▼────────────┐
              │  Anomaly Consumer       │  Detección de anomalías
              │  (streaming worker)     │  Generación de alertas
              └────────────┬────────────┘
                           │
                    ┌──────▼──────┐
                    │ PostgreSQL  │  Persistencia de eventos, alertas,
                    │             │  evaluaciones de riesgo
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ FastAPI     │  Rutas: /eventos, /riesgo, /mapa,
                    │ (lectura)   │  /dashboard, /sitrep
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │ React 19    │  Visualización: tableros, mapas,
                    │ (frontend)  │  alertas, SITREPs
                    └─────────────┘
```

### 2.2 Flujo de autenticación

```
┌──────────┐     POST /api/auth/login      ┌──────────┐
│  Client  │ ──────────────────────────────▶│ FastAPI  │
│ (React)  │                                │  Auth    │
│          │◀───── JWT Token (HS256) ──────│          │
└────┬─────┘                                └──────────┘
     │
     │  Authorization: Bearer <token>
     │
     ▼
┌──────────────────────────────────────────────┐
│             Middleware Chain                   │
│                                                │
│  1. rate_limit (Redis/in-memory)              │
│     └─ General: 100 req/min                   │
│     └─ Login: 5 req/15min                     │
│     └─ External data: 20 req/min              │
│                                                │
│  2. correlation_id (UUID por request)         │
│                                                │
│  3. metrics (conteo de requests, latencia)    │
│                                                │
│  4. security_headers (HSTS, CSP, etc.)        │
│                                                │
│  5. JWT verification + role extraction        │
│     └─ Roles: admin > analyst > viewer        │
└──────────────────────────────────────────────┘
```

---

## 3. Componentes detallados

### 3.1 Base de datos — PostgreSQL 15 + pgvector

| Parámetro | Valor |
|-----------|-------|
| Versión | 15 |
| Extensión | pgvector (búsqueda vectorial para embeddings) |
| Pool de conexiones | pool_size=10, max_overflow=20 |
| Pre-ping | Activo (pool_pre_ping=True) |
| Modo | Single-node, sin replicación |

**Tablas principales:** events, raw_items, alerts, audit_logs, users, situation_reports, incidents, own_units, critical_assets, geofences, news_articles, national_context, risk_assessments, anomaly_records, source_configs.

### 3.2 Cache y rate limiting — Redis 7

| Función | Configuración |
|---------|---------------|
| Cache de queries | TTL configurable por tipo de dato |
| Rate limiting | Ventanas deslizantes, counters por IP/usuario |
| Sesiones | JWT stateless (Redis usado para rate limiting, no sesiones) |
| Socket timeout | Configurable, con retry_on_timeout |
| Fallback | In-memory si Redis no está disponible |

### 3.3 Message broker — Apache Kafka 7.5

| Parámetro | Valor |
|-----------|-------|
| Brokers | 1 (single-node) |
| Topics | raw_items, nlp_results, event_results, risk_results |
| Producer | threading.Lock para concurrencia |
| Consumidores | 4 workers (NLP, Event, Risk, Anomaly) |
| Replicación | Ninguna (single broker) |

### 3.4 Motor de riesgo v2.3.0

| Capa | Descripción |
|------|-------------|
| Reglas base | Umbrales configurables por tipo de amenaza |
| Scoring | Puntuación compuesta (0-100) |
| Detección de picos | Análisis de series temporales para incrementos anómalos |
| Similitud por embeddings | Comparación semántica con eventos históricos |
| Persistencia | Cada evaluación se almacena en `risk_assessments` |

### 3.5 Pipeline NLP

| Componente | Tecnología | Función |
|------------|-----------|---------|
| Tokenización | spaCy (es_core_news_lg) | Segmentación, lematización |
| NER | spaCy | Named Entity Recognition (personas, organizaciones, lugares) |
| Sentimiento | spaCy + reglas | Clasificación positivo/negativo/neutro |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Representación vectorial semántica |
| Backend | PyTorch | Inferencia de modelos |

---

## 4. Headers de seguridad (HTTP)

| Header | Valor | Contexto |
|--------|-------|----------|
| `X-Content-Type-Options` | `nosniff` | Siempre |
| `X-Frame-Options` | `DENY` | Siempre |
| `X-XSS-Protection` | `1; mode=block` | Siempre |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Siempre |
| `Permissions-Policy` | Restringido | Siempre |
| `Content-Security-Policy` | Configurado | Solo en producción |
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` | Solo en producción |

---

## 5. Health checks

| Endpoint | Verifica | Modo |
|----------|----------|------|
| `GET /health/live` | Proceso activo | Liveness probe (Kubernetes/Docker) |
| `GET /health/ready` | DB + Redis + Kafka | Readiness probe |
| `GET /health` | DB + Redis + Kafka + pool status + uptime | Detallado (dashboard admin) |

---

## 6. Validación de producción

El sistema **rechaza arrancar** si faltan estas variables en modo producción:

| Variable | Descripción |
|----------|-------------|
| `JWT_SECRET` | Secreto para firmar tokens JWT (mínimo 32 caracteres) |
| `CORS_ORIGINS` | Orígenes permitidos (no puede ser `*` en producción) |
| `ADMIN_USERNAME` | Usuario administrador inicial |
| `ADMIN_PASSWORD` | Contraseña administrador (mínimo 8 caracteres) |

---

## 7. Stack tecnológico completo

```
┌─────────────────────────────────────────────────┐
│                  FRONTEND                         │
│  React 19 · TypeScript · Vite · Tailwind CSS    │
├─────────────────────────────────────────────────┤
│                  BACKEND                          │
│  FastAPI · Python 3.11+ · Pydantic v2           │
│  SQLAlchemy 2.0 · asyncpg                       │
├─────────────────────────────────────────────────┤
│               NLP / ML                           │
│  spaCy 3.7 · sentence-transformers 2.2          │
│  PyTorch 2.1 · pgvector                         │
├─────────────────────────────────────────────────┤
│            DATA / MESSAGING                      │
│  PostgreSQL 15 · Redis 7 · Apache Kafka 7.5     │
├─────────────────────────────────────────────────┤
│            DEVOPS / INFRA                        │
│  Docker · Docker Compose · bash scripts          │
├─────────────────────────────────────────────────┤
│            TESTING / QA                          │
│  pytest 8 · ruff 0.4 · bandit 1.7 · pip-audit  │
└─────────────────────────────────────────────────┘
```
