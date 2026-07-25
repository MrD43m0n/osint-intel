# OSINT Intel

Plataforma de inteligencia de fuentes abiertas (OSINT) enfocada en monitoreo y análisis de eventos en Perú. Procesa datos públicos en tiempo real usando NLP, embeddings de machine learning, correlación de eventos y puntuación de riesgo.

## Características

- **Procesamiento NLP**: Extracción de entidades, keywords y detección de idioma en español
- **Correlación de eventos**: Agrupación automática usando similitud de coseno de embeddings
- **Motor de riesgos**: Puntuación compuesta (0.0-1.0) con 10 señales ponderadas
- **Pipeline de streaming**: Kafka para procesamiento asíncrono de eventos
- **Dashboard interactivo**: Mapas, gráficos y KPIs en tiempo real
- **Detección de picos**: Algoritmo para identificar anomalías en menciones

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
git clone <repo-url>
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
├── docker-compose.yml          # Orquestación de infraestructura
├── README.md                   # Documentación del proyecto
├── PROJECT_DOCUMENTATION.txt   # Documentación técnica detallada
├── backend/                    # Backend Python FastAPI
│   ├── app/
│   │   ├── main.py             # Punto de entrada de la API
│   │   ├── core/               # Módulos de infraestructura
│   │   ├── models/             # Modelos ORM (SQLAlchemy)
│   │   ├── routes/             # Endpoints de FastAPI
│   │   ├── schemas/            # Esquemas Pydantic
│   │   ├── services/           # Lógica de negocio
│   │   ├── utils/              # Funciones de utilidad
│   │   └── db/                 # Inicialización de base de datos
│   ├── tests/
│   ├── requirements.txt
│   └── .env
└── frontend/                   # Frontend React TypeScript
    ├── src/
    │   ├── components/         # Componentes de UI
    │   ├── types/              # Definiciones de tipos
    │   ├── store/              # Gestión de estado (Zustand)
    │   └── data/               # Datos mock (solo para desarrollo)
    ├── package.json
    └── vite.config.ts
```

## API Endpoints

### Health Check
- `GET /health` - Verificar estado de la API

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

## Pipeline de Procesamiento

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

## Configuración

El archivo `backend/.env` contiene las variables de entorno:
```
DATABASE_URL=postgresql://osint:osint@localhost:5433/osint_db
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_URL=redis://localhost:6379/0
```

## Escalabilidad

Para escalar el proyecto:
- Añadir más fuentes de datos reales (RSS, APIs de noticias)
- Escalar Kafka con más brokers y particiones
- Implementar autenticación (JWT/OAuth2)
- Añadir pruebas unitarias e integración
- Usar Redis para caché de consultas frecuentes

## Mejoras Recientes

### Bug Fixes
- Corregido typo `undero_review` → `under_review` en `status.py`
- Decorador `@cached` ahora soporta funciones async
- Dockerfile ahora instala todas las dependencias (consolidado a un solo `requirements.txt`)

### Seguridad
- WebSocket endpoints ahora verifican roles de usuario
- Rate limiting reforzado en auth (5 login/60s, 2 register/600s)
- Protección contra fuerza bruta con tracking por username+IP
- Audit logging en intentos de login fallidos

### CI/CD
- Pipeline GitHub Actions con lint, test, build Docker e integration tests
- Backend: ruff lint + mypy + pytest con coverage
- Frontend: eslint + TypeScript check + build
- Docker build con cache de capas

### AI / RAG Agent
- Consultas en lenguaje natural sobre los datos OSINT
- Búsqueda semántica con pgvector + sentence-transformers
- Soporte para filtros por ubicación y nivel de riesgo
- Endpoint de sugerencias basado en datos disponibles

### Testing
- Tests de integración con PostgreSQL real
- Tests del servicio RAG con mocks
- Coverage config actualizada (eliminados archivos inexistentes)

## Licencia

MIT

## Contacto

Para dudas o sugerencias, abrir un issue en el repositorio.
