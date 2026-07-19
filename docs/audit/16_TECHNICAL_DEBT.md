# 16. Inventario de Deuda Técnica

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha** | Julio 2026 |
| **Versión evaluada** | rama `improvement/security-scalability-audit` (11 commits) |
| **Herramientas** | ruff 0 errores, bandit 0 HIGH/MEDIUM, pip-audit 0 fixable, pytest 162 pass |

---

## 1. Resumen Ejecutivo

| Prioridad | Ítems | Estado |
|-----------|-------|--------|
| P0 (Crítico) | 0 | ✅ Sin deuda P0 restante |
| P1 (Alto) | 3 | ⚠️ Requieren atención antes de producción |
| P2 (Medio) | 5 | ⚠️ Planificar para fase de producción |
| P3 (Bajo) | 4 | ℹ️ Mantenimiento rutinario |
| **Total** | **12** | |

---

## 2. P0 — Crítico (Ninguno restante)

Todos los ítems P0 identificados en la Fase 0 han sido resueltos:

| Ítem original | Resolución | Commit |
|---------------|------------|--------|
| Sin repositorio Git | `git init` + .gitignore completo | 2611aac |
| token.txt expuesto | Eliminado del repositorio | 2611aac |
| Contraseñas débiles en ejemplos | Reemplazadas por placeholders | 2611aac |
| pickle.load() inseguro | Migrado a joblib + SHA-256 verification | 6bae233 |
| httpx verify=False | Cambiado a verify=True | 6bae233 |
| hashlib.md5() débil | Migrado a hashlib.sha256 | 6bae233 |

---

## 3. P1 — Alto (Requieren resolución antes de producción)

### DT-P1-001: Tests de Frontend Ausentes

| Campo | Valor |
|-------|-------|
| **Componente** | Frontend (React 19 + TypeScript) |
| **Descripción** | 0 tests unitarios ni de integración en los 85 archivos TS/TSX |
| **Impacto** | Regresiones visuales o funcionales pueden llegar a producción sin detección |
| **Esfuerzo estimado** | 2–4 semanas (setup + tests críticos) |
| **Herramientas sugeridas** | Vitest + React Testing Library |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Cobertura objetivo** | Mínimo 60% en componentes críticos |

**Archivos afectados (críticos para testing):**

- `src/App.tsx` — Router principal
- `src/components/Dashboard.tsx` — Panel principal
- `src/components/Login.tsx` — Autenticación
- `src/stores/` — Estado global (Zustand)
- `src/services/` — Comunicación con API
- `src/components/C2/` — Common Operating Picture
- `src/components/SITREP/` — Reportes de situación

**Esfuerzo desglosado:**

| Tarea | Tiempo |
|-------|--------|
| Setup Vitest + RTL + configuración | 2–3 días |
| Tests de stores (Zustand) | 2–3 días |
| Tests de servicios API | 2–3 días |
| Tests de componentes críticos | 5–7 días |
| Tests de utilidades y hooks | 2–3 días |
| Integración en CI pipeline | 1 día |

---

### DT-P1-002: Sin Alta Disponibilidad (HA)

| Campo | Valor |
|-------|-------|
| **Componente** | Infraestructura completa |
| **Descripción** | Despliegue single-node con Docker Compose. Sin load balancer, sin réplicas, sin failover |
| **Impacto** | Fallo de hardware = plataforma fuera de servicio completamente |
| **Esfuerzo estimado** | 2–4 semanas |
| **Prioridad** | P1 |
| **Estado** | Abierto |
| **Componentes afectados** | Backend (FastAPI), PostgreSQL, Redis, Kafka |

**Arquitectura actual vs. objetivo:**

```
ACTUAL (single-node):
┌─────────────────────────────┐
│  Servidor único              │
│  ├─ FastAPI (1 worker)      │
│  ├─ PostgreSQL 15 (single)  │
│  ├─ Redis 7 (standalone)    │
│  ├─ Kafka (1 broker)        │
│  └─ Frontend (nginx)        │
└─────────────────────────────┘

OBJETIVO (multi-node):
┌──────────┐     ┌──────────┐
│  Node 1  │     │  Node 2  │
│  FastAPI │◄───►│  FastAPI │
│  Redis   │     │  Redis   │
│  Kafka   │     │  Kafka   │
└────┬─────┘     └────┬─────┘
     │                │
     └───────┬────────┘
             │
     ┌───────┴────────┐
     │  Load Balancer  │
     │  (nginx/HAProxy)│
     └───────┬────────┘
             │
     ┌───────┴────────┐
     │  PostgreSQL    │
     │  (Primary +    │
     │   Replica)     │
     └────────────────┘
```

**Esfuerzo desglosado:**

| Tarea | Tiempo |
|-------|--------|
| Configurar load balancer (nginx) | 2–3 días |
| PostgreSQL streaming replication | 3–5 días |
| Redis Sentinel setup | 2–3 días |
| Kafka multi-broker (3 brokers) | 3–5 días |
| FastAPI multi-worker (Gunicorn) | 1 día |
| Testing de failover | 3–5 días |
| Documentación de despliegue | 2 días |

---

### DT-P1-003: Sin Plan de Disaster Recovery Probado

| Campo | Valor |
|-------|-------|
| **Componente** | Operaciones |
| **Descripción** | Scripts de backup/restore existen pero no se ha ejecutado un exercise formal |
| **Impacto** | No se conoce el RTO real. La recuperación puede fallar en el momento crítico |
| **Esfuerzo estimado** | 1–2 semanas |
| **Prioridad** | P1 |
| **Estado** | Abierto |

**Elementos faltantes:**

- [ ] Documento formal de DR con RTO/RPO definidos
- [ ] Exercise de backup/restore documentado con resultados
- [ ] Runbook de recuperación paso a paso
- [ ] Backup de Kafka topics
- [ ] Backup de Redis (RDB/AOF)
- [ ] Verificación de integridad post-restore
- [ ] Prueba de que la aplicación funciona correctamente después de restore
- [ ] Backup off-site (no en el mismo servidor)
- [ ] Simulacro de recuperación programado (trimestral)

---

## 4. P2 — Medio (Planificar para fase de producción)

### DT-P2-001: Sin OpenTelemetry

| Campo | Valor |
|-------|-------|
| **Componente** | Observabilidad |
| **Descripción** | Métricas colectadas internamente pero sin distributed tracing ni exportación estándar |
| **Impacto** | Difícil diagnosticar latencia en pipeline Kafka multi-step |
| **Esfuerzo estimado** | 1–2 semanas |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Solución** | Integrar `opentelemetry-api` + `opentelemetry-sdk` + instrumentadores de FastAPI, SQLAlchemy, Redis, Kafka |

---

### DT-P2-002: Sin Grafana / Dashboards Externos

| Campo | Valor |
|-------|-------|
| **Componente** | Observabilidad |
| **Descripción** | Métricas disponibles solo vía admin API, sin visualización persistente |
| **Impacto** | Sin historial de métricas, sin alertas visuales, sin dashboards compartidos |
| **Esfuerzo estimado** | 1–2 semanas |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Solución** | Prometheus + Grafana (self-hosted) o Datadog/Grafana Cloud |

**Dashboards necesarios:**

- Pipeline health (ingestion → NLP → Event → Risk)
- Request latency (p50, p95, p99) por endpoint
- Error rates (4xx, 5xx) por ruta
- Database connection pool utilization
- Kafka consumer lag
- Redis hit rate y memory usage
- Disk usage para backups

---

### DT-P2-003: Sin Escaneo de Contenedores

| Campo | Valor |
|-------|-------|
| **Componente** | Seguridad CI/CD |
| **Descripción** | Docker images no escaneadas por vulnerabilidades conocidas |
| **Impacto** | Vulnerabilidades en base images o dependencias del sistema operativo |
| **Esfuerzo estimado** | 2–3 días |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Solución** | Trivy o Grype en pipeline CI/CD, bloquear deploy si hay HIGH/CRITICAL |

---

### DT-P2-004: Sin CD Pipeline

| Campo | Valor |
|-------|-------|
| **Componente** | DevOps |
| **Descripción** | CI ejecuta tests y análisis estático, pero no hay deploy automatizado |
| **Impacto** | Deploy manual es lento, propenso a errores, y sin auditoría |
| **Esfuerzo estimado** | 1–2 semanas |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Solución** | GitHub Actions CD con deploy a staging automático y producción manual con approval |

---

### DT-P2-005: Sin Gestión Profesional de Secretos

| Campo | Valor |
|-------|-------|
| **Componente** | Seguridad |
| **Descripción** | Secretos en archivos .env, sin rotación automática, sin auditoría de acceso |
| **Impacto** | Credenciales expuestas en disco, sin trazabilidad de acceso a secretos |
| **Esfuerzo estimado** | 1–2 semanas |
| **Prioridad** | P2 |
| **Estado** | Abierto |
| **Solución** | HashiCorp Vault, AWS Secrets Manager, o Azure Key Vault |

**Secretos que deben gestionarse:**

- JWT_SECRET
- DATABASE_URL (credenciales)
- ADMIN_PASSWORD
- Credenciales de servicios externos (CNAT, APIs)
- API keys de fuentes de datos

---

## 5. P3 — Bajo (Mantenimiento rutinario)

### DT-P3-001: PydanticDeprecatedSince20 (FileOut)

| Campo | Valor |
|-------|-------|
| **Componente** | Backend (schemas) |
| **Descripción** | Uso de `class Config` en schemas Pydantic V1 style, deprecated en V2 |
| **Impacto** | Warning en tests, posible remoción en Pydantic V3 |
| **Esfuerzo estimado** | 1 día |
| **Prioridad** | P3 |
| **Estado** | Abierto |
| **Fix** | Migrar `class Config` a `model_config = ConfigDict(...)` |

---

### DT-P3-002: StarletteDeprecationWarning (httpx)

| Campo | Valor |
|-------|-------|
| **Componente** | Backend (tests / HTTP client) |
| **Descripción** | `httpx` 0.27+ requiere parámetros posicionales explícitos en `MockTransport` |
| **Impacto** | Warning en tests |
| **Esfuerzo estimado** | Medio día |
| **Prioridad** | P3 |
| **Estado** | Abierto |
| **Fix** | Actualizar llamadas a `MockTransport` con parámetros posicionales |

---

### DT-P3-003: PyTorch Pinneado a Versión Específica

| Campo | Valor |
|-------|-------|
| **Componente** | Backend (ML) |
| **Descripción** | `torch==2.11.0` pinneado en requirements.txt |
| **Impacto** | Sin actualizaciones automáticas de seguridad para PyTorch |
| **Esfuerzo estimado** | 1–2 días (upgrade + testing) |
| **Prioridad** | P3 |
| **Estado** | Abierto |
| **Nota** | Upgrade grande (>2GB), requiere testing de compatibilidad con spaCy y sentence-transformers |

---

### DT-P3-004: setuptools Pinneado

| Campo | Valor |
|-------|-------|
| **Componente** | Backend (build tools) |
| **Descripción** | `setuptools<82` pinneado por compatibilidad con torch |
| **Impacto** | Restringe versiones de herramientas de build |
| **Esfuerzo estimado** | Bajo (resuelto al actualizar torch) |
| **Prioridad** | P3 |
| **Estado** | Abierto (dependiente de DT-P3-003) |

---

## 6. Mapa de Dependencias de Deuda Técnica

```
DT-P1-002 (HA) ──────► DT-P2-001 (OpenTelemetry) ──────► DT-P2-002 (Grafana)
                    │                                      │
                    └──── DT-P2-004 (CD Pipeline) ─────────┘
                         │
                         └──── DT-P2-003 (Container Scanning)

DT-P1-003 (DR) ──────► DT-P2-005 (Secret Management)
                    │
                    └──── DT-P2-004 (CD Pipeline)

DT-P1-001 (Tests FE) ──► DT-P2-004 (CD Pipeline)

DT-P3-003 (torch) ──────► DT-P3-004 (setuptools)
```

**Dependencia clave:** El CD pipeline (DT-P2-004) habilita la automatización de testing (DT-P1-001), scanning de contenedores (DT-P2-003), y despliegue de observabilidad (DT-P2-001/002). Debe priorizarse después de resolver los P1.

---

## 7. Métricas de Deuda Técnica

### Por Archivos Afectados

| Prioridad | Archivos directos | Archivos indirectos | Total |
|-----------|-------------------|---------------------|-------|
| P1 | 85 (frontend) + infra | Backend core | ~120 |
| P2 | 10–15 config | CI/CD, Docker | ~25 |
| P3 | 5–8 | — | ~8 |
| **Total** | **~150** | **~120** | **~270** |

### Por Esfuerzo Total

| Prioridad | Esfuerzo estimado | Equivalente personas-semana |
|-----------|-------------------|----------------------------|
| P1 | 5–8 semanas | 1 persona × 2 meses |
| P2 | 4–6 semanas | 1 persona × 1.5 meses |
| P3 | 1 semana | 1 persona × 1 semana |
| **Total** | **10–15 semanas** | **1 persona × 3 meses** |

---

## 8. Estrategia de Reducción de Deuda

### Corto plazo (1-2 semanas)

1. Corregir deprecaciones P3 (DT-P3-001, DT-P3-002) — esfuerzo bajo
2. Setup de Vitest + RTL para frontend (DT-P1-001) — iniciar con componentes críticos

### Mediano plazo (2-6 semanas)

3. Ejercer DR formal (DT-P1-003) — con documentación completa
4. Despliegue multi-node (DT-P1-002) — con load balancer mínimo
5. CD pipeline (DT-P2-004) — habilita automatización del resto

### Largo plazo (1-3 meses)

6. Observabilidad externa (DT-P2-001 + DT-P2-002)
7. Secret management (DT-P2-005)
8. Container scanning (DT-P2-003)
9. Upgrade de torch (DT-P3-003)

---

## 9. Criterios de Cierre de Deuda

| Prioridad | Criterio de cierre |
|-----------|---------------------|
| P1 | Todos los ítems P1 cerrados antes de despliegue en producción |
| P2 | Todos los ítems P2 cerrados antes de uso por usuarios externos |
| P3 | Cerrados antes de release estable v1.0 |
