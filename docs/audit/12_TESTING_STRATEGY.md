# Estrategia de Testing — OSINT Intel

## 1. Resumen ejecutivo

Este documento evalúa la infraestructura actual de testing del proyecto OSINT Intel, identifica gaps críticos (especialmente en frontend y E2E) y propone una estrategia completa de testing por fases. El backend cuenta con 162 tests pytest bien estructurados, pero el frontend no tiene framework de testing ni tests escritos.

**Objetivo:** Establecer una pirámide de testing completa que cubra unit, integration, E2E, load y security testing para backend y frontend.

## 2. Estado actual

### 2.1 Resumen de cobertura

| Capa | Tests | Framework | Estado |
|---|---|---|---|
| Backend unit | ~120 | pytest | Implementado |
| Backend integration (routes) | ~36 | pytest + TestClient | Implementado |
| Backend E2E | 6 | pytest (requieren server corriendo) | Implementado |
| Frontend unit | 0 | Ninguno | No implementado |
| Frontend component | 0 | Ninguno | No implementado |
| Frontend E2E | 0 | Ninguno | No implementado |
| Load testing | 0 | Ninguno | No implementado |
| Security testing | 0 (parcial: bandit) | bandit (SAST) | Parcial |

### 2.2 Detalle de tests backend

#### Tests de routes (HTTP endpoints)

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_health.py` | 3 | `/health`, `/health/live`, `/health/ready` |
| `test_auth.py` | 8 | register, login (success + error), me, check |
| `test_kpis.py` | 2 | KPIs autenticados |
| `test_events.py` | 3 | List events, locations, auth required |
| `test_alerts.py` | 3 | List alerts, filter by severity, auth required |
| `test_cop.py` | 2 | COP kpis endpoint, auth required |

#### Tests de módulos core

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_cached.py` | 7 | Cache hit/miss, redis down, key diff, setex failure, custom prefix, metadata |
| `test_rate_limiter.py` | 11 | InMemory: allow/block/expire/remaining/multi-key; Redis: check/block/get_remaining/error handling |

#### Tests de servicios

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_embedding_service.py` | 7 | Empty, None, cosine similarity (identical, orthogonal, opposite, zero, both zero, none) |
| `test_spike_detector.py` | 4 | Normal, no filter, baseline zero, high threshold |
| `test_websocket_manager.py` | 5 (+3 skipped) | Connect, disconnect, not present, broadcast (skip async), broadcast sync |

#### Tests de utils

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_time_utils.py` | 4 | Returns datetime, naive utc, recent timestamp, correct utc offset |
| `test_coords.py` | 6 | Known location, district overrides, region fallback, unknown, all none, known district |

### 2.3 Infraestructura de testing

#### pytest.ini

```ini
[pytest]
testpaths = tests
markers =
    route: tests de rutas HTTP (usa TestClient)
    core: tests de módulos core
    service: tests de servicios
    slow: tests lentos (+5s)
    asyncio: tests asíncronos
```

#### conftest.py — Fixtures principales

| Fixture | Descripción | Uso |
|---|---|---|
| `client` | TestClient de FastAPI sin lifespan | Tests que no requieren BD real |
| `auth_client` | TestClient con token JWT válido | Tests de endpoints protegidos |
| `mock_db` | MagicMock de sesión SQLAlchemy | Tests de servicios con BD mockeada |
| `mock_user` | Objeto User simulado (`id=1`, `role="admin"`) | Tests de autorización |
| `override_auth` | Parchea `get_current_user` | Tests con usuario autenticado |
| `override_db` | Parchea `get_db` | Tests con DB mockeada |

### 2.4 CI/CD testing

| Herramienta | Tipo | Integración | Estado |
|---|---|---|---|
| `pytest` | Unit/Integration | GitHub Actions | Implementado |
| `bandit` | SAST (Python) | GitHub Actions | Implementado |
| `ruff` | Linting (Python) | GitHub Actions | Implementado |
| `pip-audit` | Dependency scanning | GitHub Actions | Implementado |
| `mypy` | Type checking (Python) | GitHub Actions | Implementado |

### 2.5 Cobertura por componente

| Componente | Archivos Python | Tests | Cobertura estimada |
|---|---|---|---|
| `app/routes/` | ~12 | 21 | Alta |
| `app/core/` | ~8 | 18 | Media-Alta |
| `app/services/` | ~30 | 16 | Media |
| `app/models/` | ~10 | 0 (tested via routes) | Baja directa |
| `app/utils/` | ~5 | 10 | Media |
| `app/streaming/` | ~8 | 0 | Baja |
| `app/services/cop_engine/` | ~15 | 0 | Baja |
| **Frontend** | **85 TS/TSX** | **0** | **Ninguna** |

## 3. Carencias detectadas

### 3.1 Frontend: sin framework de testing

| Aspecto | Problema |
|---|---|
| Sin Vitest/Jest | No hay configuración de testing en `frontend/package.json` |
| Sin React Testing Library | No hay tests de componentes |
| Sin tests de hooks | Custom hooks sin cobertura |
| Sin tests de servicios API | Servicios frontend sin verificación |
| Sin snapshot tests | Sin verificación visual |

**Impacto:** Cualquier cambio en el frontend se prueba manualmente. Regresiones visuales y funcionales solo se detectan en producción.

### 3.2 Sin tests E2E

| Aspecto | Problema |
|---|---|
| Sin Playwright/Cypress | No hay tests de flujo completo |
| Tests E2E existentes | 6 tests pytest que requieren server corriendo (frágiles) |
| Sin testing de flujos de usuario | Login, búsqueda, alertas no verificados end-to-end |
| Sin testing cross-browser | Solo se prueba en un navegador |

**Impacto:** Los flujos críticos de usuario (login, búsqueda, alertas) no se verifican de extremo a extremo.

### 3.3 Sin load testing

| Aspecto | Problema |
|---|---|
| Sin Locust/k6 | No hay tests de carga |
| Sin benchmarks de latencia | No se conoce el throughput máximo |
| Sin testing de concurrencia | No se verifica comportamiento bajo carga |
| Sin testing de Kafka under load | Pipeline no probado con alto volumen |

**Impacto:** No se conocen los límites del sistema. Problemas de rendimiento solo se detectan en producción.

### 3.4 Testing de seguridad limitado

| Aspecto | Herramienta | Estado | Cobertura |
|---|---|---|---|
| SAST (Python) | bandit | Implementado | Código Python |
| SAST (TypeScript) | Ninguno | No implementado | Frontend sin análisis |
| DAST | Ninguno | No implementado | Sin testing de runtime |
| OWASP ZAP | Ninguno | No implementado | Sin scanning de endpoints |
| Dependency scanning | pip-audit | Implementado | Solo Python |
| Secret scanning | Ninguno | No implementado | Sin detección de secrets |
| Container scanning | Ninguno | No implementado | Sin análisis de imágenes |

### 3.5 Integration testing con infraestructura real

| Aspecto | Problema |
|---|---|
| DB real en tests | Tests usan mock_db, no DB real |
| Redis real en tests | Tests mockean Redis, no usan instancia real |
| Kafka real en tests | No hay tests de consumers con Kafka real |
| Docker Compose testing | No hay profile de testing en docker-compose |

### 3.6 Frontend: sin testing de accesibilidad

| Aspecto | Problema |
|---|---|
| Sin axe-core | No se verifican reglas WCAG |
| Sin Lighthouse CI | No se mantiene rendimiento de carga |
| Sin testing de keyboard navigation | No se verifica accesibilidad por teclado |

## 4. Recomendaciones

### 4.1 Frontend: Vitest + React Testing Library

**Justificación:** Vitest es más rápido que Jest para proyectos Vite. React Testing Library es el estándar para testing de componentes React.

#### Configuración propuesta

```typescript
// frontend/vitest.config.ts
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: ['node_modules/', 'src/test/'],
    },
  },
})
```

```typescript
// frontend/src/test/setup.ts
import '@testing-library/jest-dom'
```

```json
// frontend/package.json (scripts adicionales)
{
  "scripts": {
    "test": "vitest",
    "test:run": "vitest run",
    "test:coverage": "vitest run --coverage",
    "test:ui": "vitest --ui"
  },
  "devDependencies": {
    "@testing-library/react": "^16.0.0",
    "@testing-library/jest-dom": "^6.0.0",
    "@testing-library/user-event": "^14.0.0",
    "vitest": "^2.0.0",
    "@vitest/coverage-v8": "^2.0.0",
    "jsdom": "^25.0.0"
  }
}
```

#### Ejemplo de test de componente

```typescript
// src/components/__tests__/AlertCard.test.tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { AlertCard } from '../AlertCard'
import { describe, it, expect, vi } from 'vitest'

describe('AlertCard', () => {
  const mockAlert = {
    id: 1,
    title: 'Alerta de prueba',
    severity: 'high',
    timestamp: '2026-07-19T14:00:00Z',
    location: 'Lima, Peru',
  }

  it('renders alert title', () => {
    render(<AlertCard alert={mockAlert} />)
    expect(screen.getByText('Alerta de prueba')).toBeInTheDocument()
  })

  it('applies correct severity class', () => {
    render(<AlertCard alert={mockAlert} />)
    expect(screen.getByTestId('alert-card')).toHaveClass('severity-high')
  })

  it('calls onClick when clicked', async () => {
    const user = userEvent.setup()
    const handleClick = vi.fn()
    render(<AlertCard alert={mockAlert} onClick={handleClick} />)
    await user.click(screen.getByTestId('alert-card'))
    expect(handleClick).toHaveBeenCalledWith(mockAlert.id)
  })
})
```

### 4.2 E2E Testing: Playwright

**Justificación:** Playwright soporta multi-browser, tiene tracing integrado y es más rápido que Cypress para la mayoría de casos.

#### Configuración propuesta

```typescript
// playwright.config.ts
import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: {
    command: 'docker-compose up',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
})
```

#### Ejemplo de test E2E

```typescript
// e2e/auth.spec.ts
import { test, expect } from '@playwright/test'

test.describe('Autenticación', () => {
  test('login exitoso redirige al dashboard', async ({ page }) => {
    await page.goto('/login')
    await page.fill('[data-testid="email-input"]', 'admin@osint.pe')
    await page.fill('[data-testid="password-input"]', 'password123')
    await page.click('[data-testid="login-button"]')
    
    await expect(page).toHaveURL('/dashboard')
    await expect(page.getByText('Dashboard')).toBeVisible()
  })

  test('login fallido muestra error', async ({ page }) => {
    await page.goto('/login')
    await page.fill('[data-testid="email-input"]', 'wrong@email.com')
    await page.fill('[data-testid="password-input"]', 'wrongpass')
    await page.click('[data-testid="login-button"]')
    
    await expect(page.getByText('Credenciales inválidas')).toBeVisible()
  })

  test('logout cierra sesión', async ({ page }) => {
    // Login primero
    await page.goto('/login')
    await page.fill('[data-testid="email-input"]', 'admin@osint.pe')
    await page.fill('[data-testid="password-input"]', 'password123')
    await page.click('[data-testid="login-button"]')
    await page.waitForURL('/dashboard')
    
    // Logout
    await page.click('[data-testid="user-menu"]')
    await page.click('[data-testid="logout-button"]')
    
    await expect(page).toHaveURL('/login')
  })
})
```

### 4.3 Load Testing: Locust

**Justificación:** Locust permite definir escenarios de carga en Python, usando los mismos endpoints que la API.

#### Configuración propuesta

```python
# tests/load/locustfile.py
from locust import HttpUser, task, between, events
import json

class OSINTUser(HttpUser):
    wait_time = between(1, 3)
    
    def on_start(self):
        # Login
        response = self.client.post("/api/auth/login", json={
            "email": "admin@osint.pe",
            "password": "password123"
        })
        self.token = response.json().get("access_token")
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    @task(5)
    def get_events(self):
        self.client.get("/api/events/", headers=self.headers)
    
    @task(3)
    def get_alerts(self):
        self.client.get("/api/alerts/", headers=self.headers)
    
    @task(2)
    def get_kpis(self):
        self.client.get("/api/dashboard/kpis", headers=self.headers)
    
    @task(1)
    def search_events(self):
        self.client.get("/api/events/?q=protesta", headers=self.headers)
    
    @task(1)
    def get_cop_kpis(self):
        self.client.get("/api/cop/kpis", headers=self.headers)
```

#### Ejecución

```bash
# Test de carga: 100 usuarios, rampa de 5 min
locust -f tests/load/locustfile.py \
  --host http://localhost:8000 \
  --users 100 \
  --spawn-rate 10 \
  --run-time 5m \
  --headless \
  --csv=reports/load_test

# Test de estrés: encontrar punto de quiebre
locust -f tests/load/locustfile.py \
  --host http://localhost:8000 \
  --users 500 \
  --spawn-rate 50 \
  --run-time 10m \
  --headless
```

### 4.4 Security Testing: OWASP ZAP

**Justificación:** OWASP ZAP es el estándar open-source para DAST. Detecta vulnerabilidades de runtime que SAST no encuentra.

#### Configuración propuesta

```yaml
# .github/workflows/security.yml (adición)
- name: OWASP ZAP Baseline Scan
  uses: zaproxy/action-baseline@v0.12.0
  with:
    target: http://localhost:8000
    rules_file_name: '.zap/rules.tsv'
    cmd_options: '-a'

- name: OWASP ZAP API Scan
  uses: zaproxy/action-api-scan@v0.7.0
  with:
    target: http://localhost:8000/openapi.json
    format: openapi
    cmd_options: '-a'
```

### 4.5 Integration Testing con infraestructura real

#### Docker Compose de testing

```yaml
# docker-compose.test.yml
services:
  db-test:
    image: postgres:15
    environment:
      POSTGRES_DB: osint_intel_test
      POSTGRES_USER: test_user
      POSTGRES_PASSWORD: test_password
    tmpfs:
      - /var/lib/postgresql/data  # RAM para velocidad
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U test_user -d osint_intel_test"]
      interval: 5s
      timeout: 5s
      retries: 5

  redis-test:
    image: redis:7
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  kafka-test:
    image: confluentinc/cp-kafka:7.5.0
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper-test:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka-test:9092

  zookeeper-test:
    image: confluentinc/cp-zookeeper:7.5.0
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
```

```bash
# Ejecutar integration tests con infra real
docker-compose -f docker-compose.test.yml up -d
pytest tests/integration/ -v --tb=short
docker-compose -f docker-compose.test.yml down
```

## 5. Plan de evolución por fase

### Fase Piloto (actual)

| Aspecto | Estado | Acción |
|---|---|---|
| 162 tests pytest | Implementados | Mantener, agregar tests para módulos sin cobertura |
| CI con bandit, ruff, pip-audit, mypy | Implementados | Mantener |
| Fixtures compartidas | Implementadas | Mantener |
| **Total piloto** | **Suficiente** | Cobertura backend aceptable para piloto |

### Fase Producción

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Vitest + React Testing Library | Pendiente | Configurar y escribir tests para componentes críticos |
| Tests de hooks custom | Pendiente | Cubrir hooks de API, auth, WebSocket |
| Tests de servicios frontend | Pendiente | Verificar llamadas a API y manejo de errores |
| Playwright E2E | Pendiente | Configurar y escribir tests para flujos críticos |
| Integration tests con DB real | Pendiente | Docker Compose de testing con PostgreSQL real |
| Coverage reporting | Pendiente | Integrar cobertura en CI |

### Fase Estado (Madurez completa)

| Aspecto | Estado | Acción requerida |
|---|---|---|
| Locust load testing | Pendiente | Definir escenarios y ejecutar en staging |
| OWASP ZAP DAST | Pendiente | Integrar en CI/CD |
| Testing de accesibilidad | Pendiente | axe-core + Lighthouse CI |
| Visual regression testing | Pendiente | Playwright screenshot comparison |
| Chaos engineering | Pendiente | Simular fallos de componentes |
| Test data management | Pendiente | Fixtures de producción anonimizados |

## 6. Pirámide de testing objetivo

```
                    ┌─────────┐
                    │  E2E    │  ~20 tests
                    │Playwright│  Flujos críticos
                   ─┴─────────┴─
                  ┌─────────────┐
                  │ Integration  │  ~50 tests
                  │ + Routes     │  Endpoints + DB real
                 ─┴─────────────┴─
                ┌─────────────────┐
                │   Component     │  ~80 tests
                │   (Frontend)    │  React components
               ─┴─────────────────┴─
              ┌─────────────────────┐
              │      Unit           │  ~300 tests
              │  (Backend+Frontend) │  Funciones puras, hooks, utils
             ─┴─────────────────────┴─
            ┌─────────────────────────┐
            │     Static Analysis      │
            │  bandit, ruff, mypy,     │
            │  eslint, OWASP ZAP       │
            └─────────────────────────┘
```

### Distribución objetivo por fase

| Fase | Unit | Component | Integration | E2E | Load | Security | Total |
|---|---|---|---|---|---|---|---|
| Piloto | 120 | 0 | 36 | 6 | 0 | 1 (bandit) | 163 |
| Producción | 200 | 80 | 50 | 20 | 5 | 3 | 358 |
| Estado | 300 | 80 | 50 | 20 | 10 | 5 | 465 |

## 7. Estimación de esfuerzo

| Componente | Fase | Esfuerzo estimado | Dependencias |
|---|---|---|---|
| Vitest setup + tests básicos | Producción | 3-5 días | Ninguna |
| React Testing Library tests | Producción | 5-8 días | Vitest setup |
| Playwright setup + E2E críticos | Producción | 5-8 días | Docker Compose testing |
| Integration tests con DB real | Producción | 3-5 días | Docker Compose testing |
| Coverage reporting | Producción | 1-2 días | Vitest/pytest |
| Locust load testing | Estado | 3-5 días | Staging environment |
| OWASP ZAP DAST | Estado | 2-3 días | CI pipeline |
| Accesibilidad (axe-core) | Estado | 2-3 días | Vitest setup |
| Visual regression | Estado | 3-5 días | Playwright |
| Test data management | Estado | 3-5 días | DB anonymization |

**Total estimado:** 30-49 días de desarrollo para estrategia completa.

## 8. Prioridades

1. **Crítico:** Vitest + React Testing Library para frontend (cobertura mínima)
2. **Alto:** Playwright E2E para flujos críticos (login, búsqueda, alertas)
3. **Alto:** Integration tests con DB real (validar queries complejas)
4. **Medio:** Locust load testing (conocer límites del sistema)
5. **Medio:** OWASP ZAP DAST (seguridad runtime)
6. **Bajo:** Accesibilidad, visual regression, chaos engineering
