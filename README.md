# OSINT Intel

Plataforma de inteligencia de fuentes abiertas (OSINT) enfocada en monitoreo y análisis de eventos en Perú. Procesa datos públicos en tiempo real usando NLP, embeddings de machine learning, correlación de eventos, puntuación de riesgo y consultas en lenguaje natural con IA.

## Características

- **Procesamiento NLP**: Extracción de entidades, keywords y detección de idioma en español
- **Correlación de eventos**: Agrupación automática usando similitud de coseno de embeddings
- **Motor de riesgos**: Puntuación compuesta (0.0-1.0) con 10 señales ponderadas
- **Pipeline de streaming**: Kafka para procesamiento asíncrono de eventos
- **Dashboard interactivo**: Mapas, gráficos y KPIs en tiempo real
- **Detección de picos**: Algoritmo para identificar anomalías en menciones
- **RAG Agent**: Consultas en lenguaje natural sobre los datos OSINT
- **COP (Common Operating Picture)**: Centro de comando con incidentes, activos críticos, geocercas y unidades
- **SITREP**: Generación automatizada de informes de situación

## Stack Tecnológico

### Backend (Python 3.12)
- FastAPI - Framework de API REST
- SQLAlchemy - ORM para base de datos
- PostgreSQL 15 - Base de datos relacional (pgvector **opcional** para similitud; los embeddings se guardan como texto)
- Apache Kafka - Pipeline de streaming de eventos
- Redis - Caché y datos en tiempo real
- spaCy (es_core_news_sm) - NLP en español
- sentence-transformers - Embeddings de texto (all-MiniLM-L6-v2)
- scikit-learn - Utilidades de machine learning

### Frontend (TypeScript/React)
- React 19 + TypeScript
- Vite - Herramienta de build
- Tailwind CSS 4 - Framework de CSS
- Leaflet - Mapas interactivos
- Recharts - Visualización de gráficos
- Zustand - Gestión de estado

### Infraestructura (Docker)
- PostgreSQL 15 (puerto 5433)
- Redis 7 (puerto 6379)
- Zookeeper 7.5.0 (puerto 2181)
- Kafka 7.5.0 (puertos 9092/9093)

## Requisitos Previos

- Docker y Docker Compose
- Python 3.12+
- Node.js 18+
- pip (gestor de paquetes Python)

## Instalación y Ejecución

### 1. Clonar el repositorio
```bash
git clone https://github.com/MrD43m0n/osint-intel.git
cd osint-intel
```

### 2. Iniciar infraestructura Docker
```bash
docker compose up -d
```

### 3. Configurar y ejecutar el backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download es_core_news_sm
uvicorn app.main:app --reload --port 8001
```

> El puerto por defecto del frontend (Vite) apunta a `http://localhost:8001`
> (`VITE_API_TARGET`). Si usas otro puerto, ajusta `VITE_API_TARGET`.
> También puedes ejecutar backend y frontend con Docker (`docker compose up -d`),
> que construye las imágenes; en redes lentas el build del backend (torch/spaCy)
> puede tardar bastante.

### 4. Configurar y ejecutar el frontend
```bash
cd frontend
npm install
npm run dev
```

El frontend se ejecutará en `http://localhost:3000` y el backend en `http://localhost:8001`.

> El proxy de desarrollo de Vite (`vite.config.ts`) reenvía únicamente `/api`.
> Para desarrollo de las alertas en vivo por WebSocket (`/c2/ws`) añade un proxy
> `'/c2'` apuntando al backend, o usa el stack Docker (nginx/backend) donde el
> WebSocket se sirve desde el mismo host.

### 5. Ingestar datos de demostración
Requiere rol **admin** (token de un usuario admin):
```bash
curl -X POST http://localhost:8001/raw-items/ingest-demo \
  -H "Authorization: Bearer <token-admin>"
```

### 6. Consultar con IA (RAG)
```bash
# Consulta en lenguaje natural
curl -X POST http://localhost:8001/ai/query \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query": "¿Qué eventos de alto riesgo hay en Lima?"}'

# Obtener sugerencias
curl http://localhost:8001/ai/suggestions \
  -H "Authorization: Bearer <token>"
```

## Estructura del Proyecto

```
osint-intel/
├── .github/workflows/ci.yml  # CI/CD pipeline
├── docker-compose.yml          # Orquestación de infraestructura
├── README.md                   # Documentación del proyecto
├── INFORME_TECNICO.md          # Informe técnico detallado
├── IDEAS_MEJORA.md             # Roadmap de mejoras
├── backend/                    # Backend Python FastAPI
│   ├── app/
│   │   ├── main.py             # Punto de entrada de la API
│   │   ├── core/               # Módulos de infraestructura
│   │   │   ├── config.py       # Configuración central
│   │   │   ├── database.py     # Conexión PostgreSQL
│   │   │   ├── auth.py         # JWT + roles + auditoría
│   │   │   ├── ws_auth.py      # Autenticación WebSocket
│   │   │   ├── cached.py       # Cache Redis (async-aware)
│   │   │   ├── rate_limiter.py # Rate limiting con brute-force protection
│   │   │   └── ...
│   │   ├── models/             # Modelos ORM (SQLAlchemy)
│   │   ├── routes/             # Endpoints de FastAPI
│   │   │   ├── ai.py           # RAG Agent endpoints
│   │   │   └── ...
│   │   ├── schemas/            # Esquemas Pydantic
│   │   ├── services/           # Lógica de negocio
│   │   │   ├── rag_service.py  # RAG Agent service (plantilla / LLM)
│   │   │   ├── llm_client.py   # Cliente LLM opcional (ollama/openai/anthropic)
│   │   │   ├── geofence_service.py        # Evaluación de geocercas
│   │   │   ├── external_bridge_service.py # Puente external_events → events
│   │   │   └── ...
│   │   ├── utils/              # Funciones de utilidad
│   │   └── db/                 # Inicialización de base de datos
│   ├── scripts/
│   │   └── e2e_pipeline_test.py # Prueba E2E del pipeline Kafka
│   ├── tests/
│   │   ├── test_integration.py # Tests con DB real (requiere osint_db_test)
│   │   ├── test_rag_llm.py     # Tests de RAG + LLM
│   │   ├── test_geofence_service.py
│   │   ├── test_external_bridge.py
│   │   ├── test_streaming_contracts.py
│   │   ├── test_nlp_spacy.py
│   │   └── ...
│   ├── requirements.txt        # Dependencias consolidadas
│   └── Dockerfile
└── frontend/                   # Frontend React TypeScript
    ├── src/
    │   ├── components/         # Componentes de UI
    │   ├── types/              # Definiciones de tipos
    │   ├── store/              # Gestión de estado (Zustand)
    │   └── data/               # Datos mock (solo para desarrollo)
    ├── package.json
    ├── Dockerfile
    └── vite.config.ts
```

## API Endpoints

### Health Check
- `GET /health` - Verificar estado de la API
- `GET /health/detailed` - Health check detallado (DB, Redis, Kafka)
- `GET /health/ready` - Readiness probe

### Autenticación
- `POST /auth/register` - Registrar usuario
- `POST /auth/login` - Iniciar sesión (con brute-force protection)
- `POST /auth/refresh` - Refrescar token
- `GET /auth/me` - Obtener perfil actual
- `PUT /auth/me` - Actualizar perfil
- `PUT /auth/me/password` - Cambiar contraseña

### Raw Items (Datos Crudos)
- `POST /raw-items/ingest-demo` - Ingestar datos de demostración (**admin**)
- `POST /raw-items/ingest-stream` - Enviar datos al pipeline Kafka (**admin**)
- `POST /raw-items/ingest-real` - Ingesta desde fuentes reales (**admin**)
- `GET /raw-items/alerts/realtime` - Obtener alertas en tiempo real
- `GET /raw-items/events/{event_id}/risk` - Obtener riesgo de un evento

### Admin (rol **admin**)
- `POST /admin/bridge/external-events?since=&limit=&source=&dry_run=true` - Puente `external_events → events` (idempotente; `dry_run=true` por defecto)
- `POST /admin/geofences/evaluate?broadcast=true` - Evaluar geocercas y emitir alertas por transición
- `GET /admin/stats`, `GET /admin/backup/status` - Estadísticas y estado de backups
- `POST /ml/train` - Reentrenar clasificador (**admin**)

### NLP
- `POST /nlp/analyze` - Analizar texto con NLP

### AI / RAG (Retrieval-Augmented Generation)
- `POST /ai/query` - Consulta OSINT en lenguaje natural
- `GET /ai/suggestions` - Obtener sugerencias de preguntas

Comportamiento del RAG:
- Búsqueda semántica con embeddings (sentence-transformers). Si la extensión
  `pgvector` está instalada usa similitud en la base; si no, cae a **coseno en
  memoria** sobre los últimos `RAG_RECENT_EVENTS_LIMIT` eventos (no se instala
  pgvector automáticamente).
- Generación con **plantilla local** por defecto o con un LLM externo opcional
  (`LLM_PROVIDER`: `none`/`ollama`/`openai_compatible`/`anthropic`; estos dos
  últimos requieren `LLM_API_KEY`).
- La respuesta incluye `answer`, `sources`, `events_found`, `incidents_found`,
  `alerts_found` **más** `modo`, `fuentes` y `aviso`.
- Nunca devuelve HTTP 500: si el LLM falla o no hay contexto, responde en
  plantilla (con `aviso`).

### Eventos
- `GET /events` - Listar eventos (con filtros)
- `GET /events/search` - Búsqueda de eventos
- `GET /events/{id}` - Detalle de evento

### COP (Common Operating Picture)
- CRUD `/cop/incidents` - Gestión de incidentes
- `/cop/layers` - Capas operacionales
- `/cop/units` - Unidades propias
- `/cop/assets` - Activos críticos
- `/cop/geofences` - Geocercas
- `/cop/kpis` - KPIs en tiempo real
- `/cop/snapshots` - Instantáneas de estado

### SITREP
- CRUD `/sitrep/reports` - Informes de situación
- `/sitrep/sources` - Fuentes de información
- `/sitrep/watchlists` - Listas de vigilancia

### WebSocket
- `ws://host/ws` - Eventos en tiempo real (requiere token)
- `ws://host/c2/ws` - Actualizaciones COP (requiere token)

## Pipeline de Procesamiento

```
Ingesta → Kafka (raw-items) → NLP Consumer → Kafka (nlp-results)
  → Event Consumer → Kafka (event-results) → Risk Consumer → Kafka (risk-results + alerts)
  → WebSocket → Frontend
```

1. **Ingesta**: Acepta datos vía API → envía a topic `raw-items` de Kafka
2. **Análisis NLP**: Consumidor NLP procesa texto → envía a `nlp-results`
3. **Procesamiento de Eventos**: Correlaciona con eventos existentes → envía a `event-results`
4. **Evaluación de Riesgos**: Calcula puntuación → genera alertas → envía a `risk-results` y `alerts`

## Modelos de Datos

### Event (Eventos Procesados)
- id, title, type, summary, location
- risk_score, risk_level (bajo/medio/alto/critico)
- mentions_count, source_diversity
- spike_score, is_spike
- embedding (vector de 384 dimensiones)
- created_at, last_updated_at

### Alert (Alertas de Riesgo)
- id, event_id, severity, message
- risk_score, status (active/reviewed)
- created_at, reviewed_at

### Incident (COP)
- id (UUID), title, status, severity, incident_type
- risk_score, location_text
- created_at, updated_at

## Configuración

El archivo `backend/.env` contiene las variables de entorno:
```
DATABASE_URL=postgresql://osint:osint@localhost:5433/osint_db
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=tu-secreto-aqui
ADMIN_USERNAME=admin
ADMIN_PASSWORD=tu-password
```

## CI/CD

Pipeline automatizado con GitHub Actions (`.github/workflows/ci.yml`):

| Job | Descripción |
|-----|-------------|
| Backend Lint | ruff check + ruff format + mypy |
| Backend Tests | pytest con PostgreSQL + Redis (services) |
| Frontend Lint | eslint + TypeScript check + build |
| Docker Build | Build de imágenes backend + frontend |
| Integration Test | Docker Compose completo + health checks |

Ejecutar localmente:
```bash
# Backend
cd backend && ruff check app/ && pytest tests/ -v

# Frontend
cd frontend && npm run lint && npm run build
```

## Seguridad

- **JWT** (HS256) con expiración configurable (24h access, 7d refresh)
- **Roles**: admin > analyst > viewer con jerarquía numérica. Las escrituras
  exigen `analyst`+ (ver "Control de acceso a escrituras").
- **Rate limiting**: 5 login/60s, 2 register/600s, 3 password_change/300s
  (requiere Redis activo; con Redis caído el limitador permite el paso)
- **Brute-force protection**: Tracking por username+IP (3 fallos → bloqueo 15min)
- **WebSocket auth**: Verificación de roles con código 4003
- **Security headers**: X-Content-Type-Options, X-Frame-Options, HSTS (production)
- **Audit logging**: Todas las acciones autenticadas registradas

## Mejoras Recientes (v1.1)

### Bug Fixes
- Corregido typo `undero_review` → `under_review` en `status.py`
- Decorador `@cached` ahora soporta funciones async
- Dockerfile consolidado a un solo `requirements.txt` con versiones pinned

### Seguridad
- WebSocket endpoints verifican roles de usuario (`ws_auth.py`)
- Rate limiting reforzado en auth
- Protección contra fuerza bruta con tracking por username+IP
- Audit logging en intentos de login fallidos

### CI/CD
- Pipeline GitHub Actions con lint, test, build Docker e integration tests
- Backend: ruff lint + mypy + pytest con coverage
- Frontend: eslint + TypeScript check + build

### AI / RAG Agent
- Consultas en lenguaje natural sobre los datos OSINT
- Búsqueda semántica con pgvector + sentence-transformers
- Filtros por ubicación y nivel de riesgo
- Endpoint de sugerencias basado en datos disponibles

### Testing
- Tests de integración con PostgreSQL real
- Tests del servicio RAG con mocks
- Coverage config actualizada

## Funcionalidad opcional (flags)

Toda la funcionalidad nueva está **apagada por defecto** (ver `.env.example`):

| Flag | Default | Descripción |
|------|---------|-------------|
| `UPLOADS_PUBLIC` | `true` | Sirve `/uploads` sin autenticación. Poner `false` en producción. |
| `KAFKA_MANUAL_COMMIT` | `false` | Commit manual de offsets en consumidores. |
| `ALERT_MIN_RISK_LEVEL` | `informativo` | Nivel mínimo de riesgo para generar alertas. |
| `NLP_USE_SPACY` | `false` | Usa spaCy para NER (si el modelo está disponible). |
| `SPACY_MODEL` | `es_core_news_sm` | Modelo de spaCy. |
| `EXTERNAL_BRIDGE_ENABLED` | `false` | Job periódico del puente `external_events → events`. |
| `EXTERNAL_BRIDGE_INTERVAL_MINUTES` | `30` | Intervalo del job del puente. |
| `EXTERNAL_BRIDGE_MAX_ROWS` | `200` | Máx. filas por ciclo del puente. |
| `EXTERNAL_BRIDGE_SINCE_HOURS` | `48` | Ventana temporal del puente. |
| `GEOFENCE_ALERTS_ENABLED` | `false` | Emite alertas WS por transición de geocerca. |
| `GEOFENCE_EVAL_EVENTS_ENABLED` | `false` | Incluye eventos en la evaluación de geocercas. |
| `RAG_RECENT_EVENTS_LIMIT` | `200` | Eventos escaneados en el fallback coseno. |
| `LLM_PROVIDER` | `none` | Proveedor LLM (`none`/`ollama`/`openai_compatible`/`anthropic`). |
| `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` / `LLM_TIMEOUT_SECONDS` | — | Configuración del proveedor LLM. |

### Control de acceso a escrituras

- `admin > analyst > viewer`. Las operaciones de **escritura** sobre COP,
  incidentes, alertas, SITREP y C2 Enhanced requieren rol **analyst** o superior;
  `viewer` recibe `403` (el frontend muestra un aviso).
- Ingesta (`/raw-items/ingest-*`), `/ml/train`, `/users/*`, `/audit/*` y
  `/admin/*` requieren rol **admin**.
- Los archivos (`/files/*`) validan propiedad y evitan escapes de `UPLOAD_DIR`.

## Mejoras Recientes (v1.2 — Reparación SACCOE)

Reparación integral en 6 fases, sin pérdida de datos. Detalle completo en
`REPORTE_REPARACION.md`.

- **Fase 1 — Control de acceso**: rechazo de tokens `refresh` como access,
  `write_requires_analyst` (escrituras solo `analyst`+), ownership y validación
  de rutas en archivos, `/uploads` protegido por `UPLOADS_PUBLIC`, aviso 403 en
  el frontend.
- **Fase 2 — Pipeline Kafka**: contratos Pydantic por topic, tipado de riesgo
  (`float`), alerta única con dedupe, DLQ y commit manual opcional.
- **Fase 3 — spaCy**: NER real bajo `NLP_USE_SPACY` con fallback a regex.
- **Fase 4 — Puente `external_events`**: `bridge_external_events` idempotente
  (tabla nueva `external_event_links`), endpoint admin con `dry_run`.
- **Fase 5 — Geocercas**: evaluación con alertas por transición (tabla nueva
  `cop_geofence_states`), geometría GeoJSON `[lng,lat]` (círculo/polígono/multipolígono).
- **Fase 6 — RAG/LLM**: detección de `pgvector`, `rollback` en errores,
  coseno en memoria, corrección `[CRITICO]`, cliente LLM opcional que nunca
  devuelve 500.

## Roadmap

Ver `IDEAS_MEJORA.md` para el roadmap completo de mejoras:
- RAG Agent con LLM (OpenAI/Mistral/Llama)
- Análisis de imágenes (YOLOv8 + OCR)
- MFA (TOTP + WebAuthn)
- PWA móvil
- Kubernetes deployment
- Multi-idioma (i18n)
- Integración COEN/INDECI

## Licencia

MIT

## Contacto

Para dudas o sugerencias, abrir un issue en el repositorio.
