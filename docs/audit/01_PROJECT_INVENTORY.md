# Inventario del Proyecto — OSINT Intel

| Campo | Valor |
|-------|-------|
| **Rama auditada** | `improvement/security-scalability-audit` |
| **Commits en rama** | 11 |
| **Fecha de auditoría** | Julio 2026 |

---

## 1. Resumen cuantitativo

| Componente | Cantidad |
|------------|----------|
| Archivos Python (backend) | 117 |
| Líneas de código Python | ~12,165 |
| Archivos TypeScript/TSX (frontend) | 85 |
| Tests automatizados | 162 (3 skipped) |
| Rutas API | 12 grupos |
| Servicios backend | 7 + 4 consumidores Kafka |
| Modelos de datos | 15+ |
| Archivos de infraestructura | 2 (docker-compose, Dockerfile) |
| Scripts operativos | 2 (backup.sh, restore.sh) |

---

## 2. Backend — Python

### 2.1 Rutas API (FastAPI)

| Ruta | Archivo | Descripción |
|------|---------|-------------|
| `/api/auth` | `routes/auth.py` | Autenticación: login, registro, refresh token, cambio de contraseña |
| `/api/dashboard` | `routes/dashboard.py` | KPIs, métricas resumidas, actividad reciente |
| `/api/eventos` | `routes/eventos.py` | CRUD de eventos de inteligencia, búsqueda, filtros |
| `/api/noticias` | `routes/noticias.py` | Gestión de noticias procesadas, fuentes, categorización |
| `/api/riesgo` | `routes/riesgo.py` | Evaluación de riesgo, scoring, historial de cambios |
| `/api/mapa` | `routes/mapa.py` | Datos geoespaciales, capas, puntos de interés |
| `/api/cop` | `routes/cop.py` | Centro de Operaciones: unidades propias, activos críticos, geocercas |
| `/api/c2_enhanced` | `routes/c2_enhanced.py` | Comando y control mejorado: incidentes, despliegues |
| `/api/sitrep` | `routes/sitrep.py` | Informes de situación (SITREP): generación, historial, exportación |
| `/api/admin` | `routes/admin.py` | Gestión administrativa: usuarios, configuración, métricas del sistema |
| `/api/health` | `routes/health.py` | Health checks: `/live`, `/ready`, detallado (DB, Redis, Kafka, pool) |
| `/api/threat_matrix` | `routes/threat_matrix.py` | Matriz de amenazas: tipología, correlación, severidad |

### 2.2 Servicios

| Servicio | Archivo | Responsabilidad |
|----------|---------|-----------------|
| `risk_engine_v2` | `services/risk_engine_v2.py` | Motor de evaluación de riesgo v2.3.0: reglas, scoring, detección de picos, similitud por embeddings |
| `ingestion_service` | `services/ingestion_service.py` | Ingesta de datos desde fuentes externas (RSS, APIs), publicación en Kafka |
| `nlp_pipeline` | `services/nlp_pipeline.py` | Pipeline de NLP: tokenización (spaCy), embeddings (sentence-transformers), entidades, sentimiento |
| `cop_service` | `services/cop_service.py` | Lógica del Centro de Operaciones: gestión de unidades, activos, geocercas |
| `noticias_service` | `services/noticias_service.py` | Procesamiento y gestión de noticias: deduplicación, categorización |
| `cnat_service` | `services/cnat_service.py` | Servicio de contexto nacional: indicadores macro, eventos relevantes |
| `streaming` | `services/streaming/` | Consumidores Kafka asíncronos (4 servicios) |

### 2.3 Consumidores Kafka (Streaming)

| Consumidor | Archivo | Topología |
|------------|---------|-----------|
| `nlp_consumer` | `services/streaming/nlp_consumer.py` | `raw_items` → procesamiento NLP → `nlp_results` |
| `event_consumer` | `services/streaming/event_consumer.py` | `nlp_results` → creación/actualización de eventos → `event_results` |
| `risk_consumer` | `services/streaming/risk_consumer.py` | `event_results` → evaluación de riesgo → `risk_results` |
| `anomaly_consumer` | `services/streaming/anomaly_consumer.py` | `risk_results` → detección de anomalías y alertas |

### 2.4 Modelos de datos (SQLAlchemy)

| Modelo | Tabla | Descripción |
|--------|-------|-------------|
| `Event` | `events` | Eventos de inteligencia procesados, con hash de contenido |
| `RawItem` | `raw_items` | Ítems crudos ingeridos antes del procesamiento NLP |
| `Alert` | `alerts` | Alertas generadas por el motor de riesgo o anomalías |
| `AuditLog` | `audit_logs` | Registro de auditoría: auth, operaciones, cambios |
| `User` | `users` | Usuarios del sistema con roles (admin/analyst/viewer) |
| `SituationReport` | `situation_reports` | Informes de situación (SITREP) generados |
| `Incident` | `incidents` | Incidentes registrados en el C2 mejorado |
| `OwnUnit` | `own_units` | Unidades propias desplegadas |
| `CriticalAsset` | `critical_assets` | Activos críticos monitoreados |
| `Geofence` | `geofences` | Geocercas para vigilancia territorial |
| `NewsArticle` | `news_articles` | Artículos de noticias procesados |
| `NationalContext` | `national_context` | Indicadores de contexto nacional |
| `RiskAssessment` | `risk_assessments` | Evaluaciones de riesgo históricas |
| `AnomalyRecord` | `anomaly_records` | Anomalías detectadas por el sistema |
| `SourceConfig` | `source_configs` | Configuración de fuentes de datos externas |

### 2.5 Core (Infraestructura de aplicación)

| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| `config` | `core/config.py` | Configuración centralizada (pydantic-settings), validación en producción |
| `database` | `core/database.py` | Pool de conexiones SQLAlchemy (pool_size=10, max_overflow=20, pool_pre_ping) |
| `redis_cache` | `core/redis_cache.py` | Cliente Redis con timeouts, retry, fallback a in-memory |
| `kafka_producer` | `core/kafka_producer.py` | Productor Kafka con `threading.Lock`, configuración single broker |
| `auth` | `core/auth.py` | JWT: emisión, verificación, extracción de roles, hash de contraseñas |
| `metrics` | `core/metrics.py` | Collector de métricas: contadores, histogramas, uptime |
| `logging_config` | `core/logging_config.py` | Logging estructurado JSON con correlation_id |
| `rate_limiter` | `core/rate_limiter.py` | Rate limiting Redis con fallback in-memory |
| `content_hash` | `core/content_hash.py` | SHA-256 de contenido para integridad de datos |

### 2.6 Utilidades

| Módulo | Archivo | Descripción |
|--------|---------|-------------|
| `content_hash` | `utils/content_hash.py` | Funciones de hashing de contenido (SHA-256) |

---

## 3. Frontend — TypeScript/React

| Categoría | Cantidad de archivos | Tecnologías |
|-----------|---------------------|-------------|
| Componentes React | ~50 | React 19, hooks funcionales |
| Páginas/Views | ~15 | React Router |
| Servicios/API client | ~10 | Axios/fetch con interceptores |
| Tipos/Interfaces | ~5 | TypeScript estricto |
| Utilidades | ~5 | Helpers, formatters |
| Configuración | ~5 | Vite, Tailwind, testing config |

---

## 4. Tests

| Categoría | Cantidad | Framework |
|-----------|----------|-----------|
| Unit tests (backend) | ~100 | pytest |
| Integration tests (backend) | ~40 | pytest + testcontainers |
| Route tests (backend) | ~22 | pytest + FastAPI TestClient |
| **Total** | **162** | pytest |
| Skipped | 3 | — |
| Frontend tests | 0 | — |

### Cobertura de linting y análisis estático

| Herramienta | Resultado |
|-------------|-----------|
| ruff (linter/formatter) | 0 errores |
| bandit (security) | 0 HIGH, 0 MEDIUM |
| pip-audit | 0 vulnerabilidades corregibles |

---

## 5. Infraestructura

### 5.1 Docker Compose

| Servicio | Imagen | Puerto | Rol |
|----------|--------|--------|-----|
| PostgreSQL 15 | `postgres:15` | 5432 | Base de datos principal con pgvector |
| Redis 7 | `redis:7` | 6379 | Cache, rate limiting, sesiones |
| Apache Kafka 7.5 | `confluentinc/cp-kafka:7.5.0` | 9092 | Message broker para pipeline asíncrono |
| Zookeeper | `confluentinc/cp-zookeeper:7.5.0` | 2181 | Coordinador de Kafka |

### 5.2 Scripts operativos

| Script | Descripción | Uso |
|--------|-------------|-----|
| `backup.sh` | Backup de PostgreSQL con `pg_dump` | Ejecución periódica (cron o manual) |
| `restore.sh` | Restauración desde backup | Recuperación ante desastres |

---

## 6. Dependencias principales (Python)

| Paquete | Versión aproximada | Uso |
|---------|-------------------|-----|
| `fastapi` | 0.110+ | Framework web |
| `uvicorn` | 0.27+ | ASGI server |
| `sqlalchemy` | 2.0+ | ORM y pool de conexiones |
| `asyncpg` / `psycopg2` | — | Driver PostgreSQL |
| `redis` | 5.0+ | Cliente Redis |
| `confluent-kafka` | 2.3+ | Cliente Kafka |
| `pydantic` / `pydantic-settings` | 2.5+ | Validación de modelos y config |
| `python-jose` | — | JWT encoding/decoding |
| `passlib` / `bcrypt` | — | Hashing de contraseñas |
| `spacy` | 3.7+ | NLP: tokenización, NER, POS tagging |
| `sentence-transformers` | 2.2+ | Embeddings semánticos |
| `torch` | 2.1+ | Backend de sentence-transformers |
| `pytest` | 8.0+ | Testing framework |
| `ruff` | 0.4+ | Linter y formatter |
| `bandit` | 1.7+ | Análisis de seguridad estático |
| `pip-audit` | 2.7+ | Auditoría de dependencias |

---

## 7. Estructura de directorios

```
osint-intel/
├── backend/
│   ├── core/                    # Infraestructura de aplicación
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── redis_cache.py
│   │   ├── kafka_producer.py
│   │   ├── auth.py
│   │   ├── metrics.py
│   │   ├── logging_config.py
│   │   ├── rate_limiter.py
│   │   └── content_hash.py
│   ├── models/                  # Modelos SQLAlchemy
│   │   ├── event.py
│   │   ├── raw_item.py
│   │   ├── alert.py
│   │   ├── audit_log.py
│   │   ├── user.py
│   │   ├── situation_report.py
│   │   ├── incident.py
│   │   ├── cop.py
│   │   └── ...
│   ├── routes/                  # Endpoints FastAPI
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   ├── eventos.py
│   │   ├── noticias.py
│   │   ├── riesgo.py
│   │   ├── mapa.py
│   │   ├── cop.py
│   │   ├── c2_enhanced.py
│   │   ├── sitrep.py
│   │   ├── admin.py
│   │   ├── health.py
│   │   └── threat_matrix.py
│   ├── services/                # Lógica de negocio
│   │   ├── risk_engine_v2.py
│   │   ├── ingestion_service.py
│   │   ├── nlp_pipeline.py
│   │   ├── cop_service.py
│   │   ├── noticias_service.py
│   │   ├── cnat_service.py
│   │   └── streaming/
│   │       ├── nlp_consumer.py
│   │       ├── event_consumer.py
│   │       ├── risk_consumer.py
│   │       └── anomaly_consumer.py
│   ├── utils/                   # Utilidades
│   │   └── content_hash.py
│   ├── tests/                   # 162 tests
│   │   ├── unit/
│   │   ├── integration/
│   │   └── routes/
│   ├── main.py                  # Entry point FastAPI
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # ~50 componentes React
│   │   ├── pages/               # ~15 vistas
│   │   ├── services/            # ~10 módulos API client
│   │   ├── types/               # ~5 interfaces TS
│   │   ├── utils/               # ~5 helpers
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── docker-compose.yml
├── scripts/
│   ├── backup.sh
│   └── restore.sh
├── .env.example
└── README.md
```
