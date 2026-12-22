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
- PostgreSQL 15 - Base de datos relacional (con pgvector para embeddings)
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
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

El modo de desarrollo usa `docker-compose.dev.yml` (backend con recarga, frontend con Vite). Sin ese archivo, `docker compose up -d` levanta la configuración de producción.

### 3. Configurar y ejecutar el backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download es_core_news_sm
uvicorn app.main:app --reload --port 8000
```

### 4. Configurar y ejecutar el frontend
```bash
cd frontend
npm install
npm run dev
```

El frontend se ejecutará en `http://localhost:3000` y el backend en `http://localhost:8000`.

### 5. Ingestar datos de demostración
```bash
curl -X POST http://localhost:8000/raw-items/ingest-demo
```

### 6. Consultar con IA (RAG)
```bash
# Consulta en lenguaje natural
curl -X POST http://localhost:8000/ai/query \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"query": "¿Qué eventos de alto riesgo hay en Lima?"}'

# Obtener sugerencias
curl http://localhost:8000/ai/suggestions \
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
│   │   │   ├── rag_service.py  # RAG Agent service
│   │   │   └── ...
│   │   ├── utils/              # Funciones de utilidad
│   │   └── db/                 # Inicialización de base de datos
│   ├── tests/
│   │   ├── test_integration.py # Tests con DB real
│   │   ├── test_rag_service.py # Tests del RAG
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
- `POST /raw-items/ingest-demo` - Ingestar datos de demostración
- `POST /raw-items/ingest-stream` - Enviar datos al pipeline Kafka
- `GET /raw-items/alerts/realtime` - Obtener alertas en tiempo real
- `GET /raw-items/events/{event_id}/risk` - Obtener riesgo de un evento

### NLP
- `POST /nlp/analyze` - Analizar texto con NLP

### AI / RAG (Retrieval-Augmented Generation)
- `POST /ai/query` - Consulta OSINT en lenguaje natural
- `GET /ai/suggestions` - Obtener sugerencias de preguntas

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
- id (UUID), title, status, priority, severity
- risk_score, location_name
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
- **Roles**: admin > analyst > viewer con jerarquía numérica
- **Rate limiting**: 5 login/60s, 2 register/600s, 3 password_change/300s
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
