# Informe Técnico de Cambios — FASE 8: Infraestructura de Testing

## 1. Resumen ejecutivo

Se creó una infraestructura completa de testing con pytest para el backend. Se agregaron 65 nuevos tests en 13 archivos, cubriendo routes, core, services y utils. Se configuraron fixtures, markers y pytest.ini. Se encontró y corrigió un bug crítico en `external_event_service.py` (NameError por falta de `from datetime import datetime`). Total: 162 tests unitarios pasan.

**Problema resuelto:** El proyecto tenía 97 tests legacy pero sin infraestructura de testing moderna: sin fixtures reutilizables, sin configuración centralizada, sin cobertura de rutas HTTP, y sin tests para los nuevos módulos (cached, rate_limiter, websocket_manager, etc).

## 2. Estado inicial

### Problemas detectados

1. **Sin pytest.ini**: No había configuración centralizada de pytest.
2. **Sin fixtures compartidas**: Cada test creaba sus propios mocks, duplicando código.
3. **Sin cobertura de rutas**: Los endpoints HTTP no tenían tests (ni siquiera health check).
4. **Sin tests para módulos nuevos**: `cached.py`, `rate_limiter.py`, `websocket_manager.py` no tenían cobertura.
5. **Bug oculto**: `external_event_service.py` importaba `datetime` pero no `from datetime import datetime`, causando NameError al importar el módulo.

## 3. Cambios realizados

### 3.1 Infraestructura pytest

**`pytest.ini`:**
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

**`conftest.py`** — Fixtures principales:

| Fixture | Descripción |
|---|---|
| `client` | TestClient de FastAPI sin lifespan (no requiere BD real) |
| `auth_client` | TestClient con token JWT válido (override `get_current_user`) |
| `mock_db` | `MagicMock()` de sesión SQLAlchemy |
| `mock_user` | Objeto User simulado con `id=1`, `role="admin"` |
| `override_auth` | Parchea `get_current_user` para tests |
| `override_db` | Parchea `get_db` para tests |

### 3.2 Tests de rutas (route tests)

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_health.py` | 3 | `/health`, `/health/live`, `/health/ready` |
| `test_auth.py` | 8 | register, login (success + error), me, check |
| `test_kpis.py` | 2 | KPIs autenticados retornan datos |
| `test_events.py` | 3 | List events, locations, auth required |
| `test_alerts.py` | 3 | List alerts, filter by severity, auth required |
| `test_cop.py` | 2 | COP kpis endpoint, auth required |

### 3.3 Tests de módulos core

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_cached.py` | 7 | Cache hit, miss, redis down, key diff, setex failure, custom prefix, metadata |
| `test_rate_limiter.py` | 11 | InMemory: allow/block/expire/remaining/multi-key; Redis: check/block/get_remaining/error handling |

### 3.4 Tests de servicios

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_embedding_service.py` | 7 | Empty, None, cosine similarity (identical, orthogonal, opposite, zero, both zero, none) |
| `test_spike_detector.py` | 4 | Normal, no filter, baseline zero, high threshold |
| `test_websocket_manager.py` | 5 (+3 skipped) | Connect, disconnect, not present, broadcast (skip async), broadcast sync |

### 3.5 Tests de utils

| Archivo | Tests | Cobertura |
|---|---|---|
| `test_time_utils.py` | 4 | Returns datetime, naive utc, recent timestamp, correct utc offset |
| `test_coords.py` | 6 | Known location, district overrides, region fallback, unknown, all none, known district |

### 3.6 Bug encontrado: `external_event_service.py`

**Error:** NameError al importar cualquier ruta que transitivamente importara `external_event_service.py`:
```
NameError: name 'datetime' is not defined
```

**Causa:** El archivo usaba `datetime.utcnow()` pero solo tenía `import datetime` (module-level), no `from datetime import datetime`.

**Fix:** Agregar `from datetime import datetime` manteniendo `import datetime`.

### 3.7 Dependencia `httpx` downgrade

Para compatibilidad con Starlette 0.36.3, se requirió `httpx<0.28` porque `httpx>=0.28` cambió `Client.__init__()` y rompe la creación de `TestClient` con `app=` como kwarg.

## 4. Resultados

| Métrica | Antes | Después |
|---|---|---|
| Tests unitarios | 97 | 162 |
| Archivos de test | ~12 | 25 |
| Cobertura de rutas HTTP | 0% | 6 endpoints cubiertos |
| Cobertura de core | 0% | cached + rate_limiter |
| Cobertura de servicios | embedding | +spike_detector, +websocket_manager |
| Cobertura de utils | 0% | time_utils, coords |
| Tiempo de ejecución | ~8s | ~13s |
| Errores de compilación TS | 0 | 0 |

## 5. Checklist de validación

- [x] `pytest tests/ --ignore=tests/test_e2e.py` → 162 passed, 3 skipped
- [x] Route tests sin BD real (mocked)
- [x] Auth tests con token JWT válido
- [x] Rate limiter tests con InMemory y Redis mock
- [x] Cached decorator tests con Redis mock
- [x] Websocket manager tests con mock websocket
- [x] Bug de datetime corregido en external_event_service.py
- [x] `httpx` downgraded a <0.28

## 6. Pruebas realizadas

```bash
python -m pytest tests/ -v --ignore=tests/test_e2e.py
# 162 passed, 3 skipped in 13.10s
```

## 7. Riesgos remanentes

- **3 tests skipped** por falta de `pytest-asyncio` para WebSocket broadcast.
- **Sin test coverage reporting**: No se ha configurado `pytest-cov` para medir cobertura.
- **Sin tests e2e automatizados**: Los 6 tests e2e requieren servidor corriendo.
- **Sin CI integration**: Los tests se ejecutan manualmente, no en CI (ver FASE 4).

## 8. Recomendaciones post-fase

1. Instalar `pytest-asyncio` y des-skippear los 3 tests de WebSocket.
2. Agregar `pytest-cov` con mínimo 70% de cobertura.
3. Automatizar tests en CI (GitHub Actions workflow existente).
4. Agregar tests para rutas restantes: users, audit, sitrep, dashboard, sources, entities, etc.
5. Agregar tests de integración con BD de prueba (PostgreSQL test container).

## 9. Archivos creados/modificados

### Creados
- `tests/pytest.ini`
- `tests/conftest.py`
- `tests/routes/test_health.py`
- `tests/routes/test_auth.py`
- `tests/routes/test_kpis.py`
- `tests/routes/test_events.py`
- `tests/routes/test_alerts.py`
- `tests/routes/test_cop.py`
- `tests/core/test_cached.py`
- `tests/core/test_rate_limiter.py`
- `tests/services/test_spike_detector.py`
- `tests/services/test_websocket_manager.py`
- `tests/utils/test_time_utils.py`
- `tests/utils/test_coords.py`

### Modificados
- `backend/app/services/external_event_service.py` — bugfix datetime import
