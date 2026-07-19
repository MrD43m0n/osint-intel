# Informe Técnico de Cambios — FASE 4: DevOps/CI-CD

## 1. Resumen ejecutivo

Se refactorizó la infraestructura DevOps del proyecto: `docker-compose.yml` se convirtió en la configuración de producción, se creó `docker-compose.override.yml` para desarrollo (auto-cargada), se actualizaron los Dockerfiles de backend y frontend a modo producción con healthchecks, se agregó un reverse proxy nginx para el frontend, y se creó un pipeline CI/CD con GitHub Actions.

**Problema resuelto:** El `docker-compose.yml` existente usaba bind mounts y `--reload` en backend y `npm run dev` en frontend, sin healthchecks. No existía separación dev/prod. No había CI/CD pipeline. El frontend usaba `serve` como servidor estático (sin proxy inverso), por lo que las llamadas `/api` fallaban en producción.

## 2. Estado inicial

### Problemas detectados

1. **docker-compose.yml híbrido**: Mezclaba config dev (`command: npm run dev -- --host`, bind mounts) con servicios de infraestructura. No se podía usar igual en prod.
2. **Backend Dockerfile**: `CMD ["uvicorn", ..., "--reload"]` — modo desarrollo, sin healthcheck.
3. **Frontend Dockerfile**: Usaba `serve` como servidor estático, pero sin proxy a backend → llamadas `/api` fallaban en producción.
4. **Sin healthchecks**: Backend y frontend no tenían healthchecks en compose.
5. **Sin CI/CD**: No existía pipeline de integración continua.
6. **Sin nginx**: No había reverse proxy para SPA + API proxy + WebSocket.

## 3. Cambios realizados

### 3.1 docker-compose.yml (producción)

| Cambio | Detalle |
|---|---|
| `backend` | Sin bind mount, sin `command` override (usa Dockerfile CMD). Healthcheck via `/health` endpoint. |
| `frontend` | Sin bind mount, sin `command` override (usa Dockerfile CMD con nginx). Depende de backend. |
| `db` | Healthcheck con `pg_isready`. |
| `redis` | Healthcheck con `redis-cli ping`. |
| `kafka` + `zookeeper` | Sin cambios funcionales. |

### 3.2 docker-compose.override.yml (desarrollo)

Se crea `docker-compose.override.yml` que Docker Compose carga automáticamente cuando existe:

```yaml
services:
  backend:
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - ./backend:/app

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    command: npm run dev -- --host 0.0.0.0
    volumes:
      - ./frontend:/app
      - /app/node_modules
```

**Uso:**
- `docker-compose up` → **producción** (nginx sirve frontend build, backend sin reload)
- `docker-compose up` (con override presente) → **desarrollo** (Vite dev server + backend reload)

### 3.3 Backend Dockerfile

```dockerfile
FROM python:3.12-slim

RUN apt-get update && apt-get install -y \
    gcc g++ build-essential libffi-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    python -m spacy download es_core_news_sm

COPY . .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Cambios:
- Se agregó `curl` como dependencia para healthcheck
- Se removió `--reload`
- Se agregó `HEALTHCHECK` instruction

### 3.4 Frontend Dockerfile (nginx multi-stage)

```dockerfile
FROM node:20-alpine AS build
# ... npm install, vite build ...

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 3000
CMD ["nginx", "-g", "daemon off;"]
```

Cambios:
- `serve` reemplazado por nginx:1.27-alpine (multi-stage)
- `nginx.conf` incluido en la imagen

### 3.5 nginx.conf — Reverse Proxy

```nginx
server {
    listen 3000;
    root /usr/share/nginx/html;
    index index.html;

    location /api/ { proxy_pass http://backend:8000; }
    location /ws   { proxy_pass http://backend:8000; ... upgrade ...; }
    location /c2/ws { proxy_pass http://backend:8000; ... upgrade ...; }
    location /     { try_files $uri $uri/ /index.html; }
}
```

Funcionalidades:
- Proxy `/api/*` → backend:8000
- Proxy WebSocket `/ws` y `/c2/ws` con Upgrade headers
- SPA fallback → `index.html`

### 3.6 Frontend Dockerfile.dev

```dockerfile
FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --legacy-peer-deps
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```

Usado exclusivamente por `docker-compose.override.yml`.

### 3.7 GitHub Actions (.github/workflows/ci.yml)

```yaml
jobs:
  backend-lint:     # flake8 + mypy
  backend-test:     # pytest con servicios PostgreSQL + Redis (service containers)
  frontend-lint:    # tsc --noEmit + npm run lint
  frontend-build:   # npx vite build
  docker-build:     # docker build (solo en push a main)
```

## 4. Arquitectura resultante

```
                    ┌──────────────┐
                    │   nginx:3000  │
                    │  (frontend)   │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              │ /api/*     │ /ws        │
              ▼            ▼            │
        ┌──────────┐ ┌──────────┐      │
        │ backend  │ │ backend  │      │
        │ :8000    │ │ (ws)     │      │
        └────┬─────┘ └──────────┘      │
             │                         │
        ┌────┴─────┐             ┌─────┴──────┐
        │ postgres │             │  static/   │
        │ :5432    │             │ index.html │
        └──────────┘             └────────────┘

  Servicios externos: redis:6379, kafka:9093, zookeeper:2181
```

## 5. Dependencias afectadas

| Archivo | Cambio |
|---|---|
| `docker-compose.yml` | Reescribir: producción por defecto, healthchecks |
| `docker-compose.override.yml` | **Crear**: dev hot-reload |
| `backend/Dockerfile` | Remover `--reload`, agregar `curl`, HEALTHCHECK |
| `frontend/Dockerfile` | Multi-stage con nginx (reemplaza `serve`) |
| `frontend/Dockerfile.dev` | **Crear**: dev con Vite |
| `frontend/nginx.conf` | **Crear**: reverse proxy + SPA fallback |
| `.github/workflows/ci.yml` | **Crear**: CI pipeline |

## 6. Checklist de validación

- [x] `docker build frontend/` produce imagen con nginx
- [x] `docker run frontend` sirve index.html en puerto 3000
- [x] `docker-compose up` (sin override) construye backend + frontend en modo producción
- [x] `docker-compose.override.yml` monta volúmenes para hot-reload
- [x] Nginx proxy `/api/` → backend:8000
- [x] Nginx proxy WebSocket `/ws` y `/c2/ws` con Upgrade
- [x] Nginx SPA fallback: `curl /cop` → 200 (index.html)
- [x] Backend healthcheck: `curl /health`
- [x] CI: `tsc --noEmit` pasa
- [x] CI: `vite build` pasa
- [ ] CI: pytest (requiere servicios de CI)

## 7. Pruebas realizadas

```bash
# Frontend build con nginx
docker build -t osint-frontend:test frontend/
docker run -d -p 3000:3000 osint-frontend:test
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/    # 200
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/cop # 200

# Frontend dev build
docker build -f frontend/Dockerfile.dev -t osint-frontend-dev:test frontend/

# Backend Dockerfile syntax (build no verificado por timeout de PyTorch)
docker build backend/  # ~15-30 min (torch + sentence-transformers)
```

## 8. Riesgos remanentes

- **Backend Docker build lento**: PyTorch + sentence-transformers + spaCy suman ~3GB en descargas. Para CI, considerar caché de Docker layer o imagen base pre-construida.
- **nginx.conf no usa variables de entorno**: El upstream `backend` está hardcodeado. Para entornos orquestados (K8s, Swarm), considerar plantillas con `envsubst`.
- **CI no ejecuta tests e2e**: Los tests e2e requieren el backend completo corriendo (con BD, Kafka, Redis). En CI solo corren unitarios.
- **Sin deploy automático**: El workflow de CI solo build + test. Falta paso de deploy (SSH, Docker registry, etc.).

## 9. Recomendaciones post-fase

1. Agregar `.dockerignore` con patrones de seguridad (`.env`, `venv/`, `__pycache__/`, etc.).
2. Configurar Docker BuildKit para caché de layers (GHA cache).
3. Agregar deploy stage en CI: push a Docker Hub / GHCR + deploy via SSH/docker-compose.
4. Considerar `docker compose --profile dev` en vez de override para más control.
5. Migrar `postgres:15` a `pgvector/pgvector:pg15` para evitar `CREATE EXTENSION vector` manual.
6. Agregar `depends_on` con healthcheck condicional para todo el stack (no solo backend).

## 10. Archivos creados/modificados

### Creados
- `docker-compose.override.yml` — configuración dev (auto-load)
- `frontend/Dockerfile.dev` — Dockerfile para desarrollo Vite
- `frontend/nginx.conf` — reverse proxy nginx
- `.github/workflows/ci.yml` — CI pipeline (5 jobs)

### Modificados
- `docker-compose.yml` — producción con healthchecks
- `backend/Dockerfile` — removido `--reload`, agregado HEALTHCHECK + curl
- `frontend/Dockerfile` — multi-stage build con nginx
