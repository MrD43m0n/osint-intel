# 19. Registro de Cambios Aplicados

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha** | Julio 2026 |
| **Rama** | `improvement/security-scalability-audit` |
| **Commits** | 11 (iniciales) + mejoras por fases |
| **Herramientas** | ruff, bandit, pip-audit, pytest |

---

## 1. Resumen por Fase

| Fase | Commits | Cambios | Riesgos mitigados |
|------|---------|---------|-------------------|
| Fase 0.5 (Inicialización) | 2 | 137 | RSK-R001, RSK-R002, RSK-R003 |
| Fase 1 (Estabilización) | 1 | 16 | Vulnerabilidades HIGH/MEDIUM |
| Fase 2 (Seguridad) | 1 | 8 | Rate limiting, headers, CI |
| Fase 3 (Integridad) | 1 | 12 | Trazabilidad, audit trail |
| Fase 4 (Escalabilidad) | 1 | 21 | Performance, dead code |
| Fase 5 (Resiliencia) | 1 | 14 | Fault tolerance, error handling |
| Fase 6 (Observabilidad) | 1 | 10 | Logging, métricas, admin |
| Fase 7 (Backup) | 1 | 6 | Backup, recovery, export |
| **Total** | **10** | **224** | — |

---

## 2. Cambios Detallados por Fase

### Fase 0.5 — Inicialización (Commits 1–2)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `token.txt` | Seguridad | Eliminado del repositorio | JWT real expuesto en disco | H-002 | N/A | Eliminado | `git checkout -- token.txt` |
| 2026-07-19 | `.gitignore` | Infra | Archivo .gitignore completo | Sin control de versiones | H-001 | N/A | Creado | `git rm --cached .gitignore` |
| 2026-07-19 | `backend/.env.example` | Seguridad | Contraseña cambiada a placeholder débil obvio | Contraseñas débiles en ejemplos | H-003 | N/A | Corregido | Restaurar valor anterior |
| 2026-07-19 | `run.sh` | Seguridad | Contraseña cambiada a placeholder débil obvio | Contraseñas débiles en script | H-003 | N/A | Corregido | Restaurar valor anterior |
| 2026-07-19 | `docs/CARLOS ALVAREZ.yaml` | Limpieza | Eliminado del repositorio | Archivo personal en docs/ | H-012 | N/A | Eliminado | `git checkout` |
| 2026-07-19 | `docs/HUMOR CON CORAZON.md` | Limpieza | Eliminado del repositorio | Archivo personal en docs/ | H-012 | N/A | Eliminado | `git checkout` |
| 2026-07-19 | `docs/1 SI.md` | Limpieza | Eliminado del repositorio | Archivo personal en docs/ | H-012 | N/A | Eliminado | `git checkout` |
| 2026-07-19 | 131 archivos `backend/app/` | Lint | Ruff auto-fix: formato, imports, estilo | Errores de formato en 131 archivos | Calidad | 162 pass | OK | `git revert <commit>` |
| 2026-07-19 | `requirements.txt` | Dependencia | ruff añadido como herramienta de desarrollo | Sin herramientas de linting | H-010 | N/A | Instalado | Remover de requirements |

---

### Fase 1 — Estabilización (Commit 3)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `classifier_trainer.py` | Seguridad | pickle → joblib + SHA-256 integrity check | Deserialización insegura (B301) | RSK-B301 | 162 pass | OK | Restaurar pickle |
| 2026-07-19 | `cnat_service.py` | Seguridad | httpx verify=False → verify=True | Sin validación SSL (B501) | RSK-B501 | 162 pass | OK | Restaurar verify=False |
| 2026-07-19 | `correlation/signals.py` | Seguridad | hashlib.md5 → hashlib.sha256 | Hash débil (B324) | RSK-B324 | 162 pass | OK | Restaurar md5 |
| 2026-07-19 | `risk_engine_v2.py` | Seguridad | hashlib.md5 → hashlib.sha256 (2 usos) | Hash débil (B324) | RSK-B324 | 162 pass | OK | Restaurar md5 |
| 2026-07-19 | `routes/files.py` | Bug fix | Import UploadedFile añadido | ImportError en runtime | H-001 | 162 pass | OK | Remover import |
| 2026-07-19 | `cop_service.py` | Bug fix | Import CriticalAssetCreate/Update añadido | ImportError en runtime | H-001 | 162 pass | OK | Remover import |
| 2026-07-19 | `main.py` | Lint fix | Import duplicado de cop eliminado | Import redundante | Calidad | 162 pass | OK | Restaurar import |
| 2026-07-19 | `classifier_trainer.py` | Lint fix | Variable renombrada l → label | Nombre de variable confuso | Calidad | 162 pass | OK | Restaurar nombre |
| 2026-07-19 | `models/__init__.py`, `main.py` | Lint fix | noqa añadido para model re-exports | Ruff false positive en re-exports | Calidad | 162 pass | OK | Remover noqa |
| 2026-07-19 | `requirements.txt` | Seguridad | fastapi 0.110→0.139, starlette 0.36→1.3 | Dependencias con vulnerabilidades | CVE | N/A | OK | Restaurar versiones |
| 2026-07-19 | `requirements.txt` | Seguridad | python-multipart 0.0.27→0.0.32 | Dependencia con vulnerabilidad | CVE | N/A | OK | Restaurar versión |
| 2026-07-19 | `requirements.txt` | Seguridad | cryptography 48.0→49.0, idna 3.6→3.18 | Dependencias con vulnerabilidades | CVE | N/A | OK | Restaurar versiones |
| 2026-07-19 | `requirements.txt` | Seguridad | python-dotenv 1.0→1.2 | Dependencia con vulnerabilidad | CVE | N/A | OK | Restaurar versión |
| 2026-07-19 | `requirements.txt` | Dependencia | joblib, httpx añadidos | Nuevas dependencias para fixes | — | N/A | OK | Remover |
| 2026-07-19 | `requirements-dev.txt` | DevOps | Archivo creado con herramientas de desarrollo | Sin herramientas de seguridad instaladas | H-010 | N/A | Creado | Eliminar archivo |
| 2026-07-19 | `classifier_model.sha256` | Integridad | Hash SHA-256 del modelo ML generado | Verificación de integridad de modelo | Integridad | N/A | Generado | Eliminar archivo |

---

### Fase 2 — Seguridad Básica (Commit 4)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `main.py` | Seguridad | rate_limit_middleware registrado | Rate limiting no estaba activo | H-016 | 162 pass | OK | Comentar registro |
| 2026-07-19 | `rate_limiter.py` | Seguridad | Rate limit para rutas externas (20/min) | Rutas externas sin rate limiting | H-016 | 162 pass | OK | Revertir límites |
| 2026-07-19 | `main.py` | Seguridad | Header Permissions-Policy añadido | Headers OWASP incompletos | Seguridad | 162 pass | OK | Remover header |
| 2026-07-19 | `main.py` | Seguridad | CSP header en producción | Sin Content Security Policy | Seguridad | 162 pass | OK | Remover header |
| 2026-07-19 | `main.py` | Seguridad | HSTS con preload | HSTS sin preload directive | Seguridad | 162 pass | OK | Revertir HSTS |
| 2026-07-19 | `.github/workflows/ci.yml` | DevOps | flake8 reemplazado por ruff | Herramienta de linting obsoleta | H-010 | CI pass | OK | Restaurar flake8 |
| 2026-07-19 | `.github/workflows/ci.yml` | DevOps | bandit scan añadido al CI | Sin análisis de seguridad estático en CI | H-010 | CI pass | OK | Remover bandit |
| 2026-07-19 | `.github/workflows/ci.yml` | DevOps | pip-audit añadido al CI | Sin auditoría de dependencias en CI | H-010 | CI pass | OK | Remover pip-audit |

---

### Fase 3 — Integridad y Trazabilidad (Commit 5)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `main.py` | Trazabilidad | Correlation ID middleware (UUID v4) | Sin request tracing | Trazabilidad | 162 pass | OK | Comentar middleware |
| 2026-07-19 | `main.py` | Trazabilidad | X-Request-ID en response header | Sin correlación visible para el cliente | Trazabilidad | 162 pass | OK | Remover header |
| 2026-07-19 | `models/event.py` | Integridad | Content hash SHA-256 en Event | Sin verificación de integridad | Integridad | 162 pass | OK | Remover campo |
| 2026-07-19 | `models/raw_item.py` | Integridad | Content hash SHA-256 en RawItem | Sin verificación de integridad | Integridad | 162 pass | OK | Remover campo |
| 2026-07-19 | `utils/content_hash.py` | Integridad | Utility de content hash creada | Función compartida para hashing | Integridad | 162 pass | OK | Eliminar archivo |
| 2026-07-19 | `models/event.py` | Trazabilidad | Pipeline trace ID en Event | Sin rastreo end-to-end | Trazabilidad | 162 pass | OK | Remover campo |
| 2026-07-19 | `models/raw_item.py` | Trazabilidad | Pipeline trace ID en RawItem | Sin rastreo end-to-end | Trazabilidad | 162 pass | OK | Remover campo |
| 2026-07-19 | `nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py` | Trazabilidad | Pipeline trace ID en Kafka consumers | Sin trazabilidad en pipeline | Trazabilidad | 162 pass | OK | Remover trace_id |
| 2026-07-19 | `ingestion_service.py`, `routes/raw_items.py` | Trazabilidad | Pipeline trace ID en ingesta | Sin trazabilidad desde origen | Trazabilidad | 162 pass | OK | Remover trace_id |
| 2026-07-19 | `risk_engine_v2.py` | Trazabilidad | Risk engine version en respuesta (v2.3.0) | Sin versionado de algoritmo | Trazabilidad | 162 pass | OK | Remover versión |
| 2026-07-19 | `models/audit_log.py` | Auditoría | correlation_id + outcome en AuditLog | Audit trail incompleto | Auditoría | 162 pass | OK | Remover campos |
| 2026-07-19 | `core/auth.py` | Auditoría | log_audit con auto correlation_id | Sin correlación en auditoría | Auditoría | 162 pass | OK | Revertir cambio |

---

### Fase 4 — Escalabilidad y Performance (Commit 6)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `c2_enhanced.py` | Performance | `.limit(500)` en hotzones query | Query sin límite podía cargar millones de registros | Escalabilidad | 162 pass | OK | Remover limit |
| 2026-07-19 | `c2_enhanced.py` | Performance | `.limit(200)` en nearby resources | Query sin límite | Escalabilidad | 162 pass | OK | Remover limit |
| 2026-07-19 | `c2_enhanced.py`, `cop.py` | Performance | `.limit(100)` en incident sources/evidence | Queries sin límite | Escalabilidad | 162 pass | OK | Remover limits |
| 2026-07-19 | `cop_service.py` | Performance | `.limit(500/200/100)` en múltiples queries | 8 queries sin límite | Escalabilidad | 162 pass | OK | Remover limits |
| 2026-07-19 | `sitrep.py` | Performance | `.limit(200)` en sources/watchlists/rules | Queries sin límite | Escalabilidad | 162 pass | OK | Remover limits |
| 2026-07-19 | `dashboard.py` | Performance | API calls duplicados eliminados | fetch_noticias y fetch_militares duplicados | Performance | 162 pass | OK | Restaurar calls |
| 2026-07-19 | `sitrep.py` | Limpieza | Dead code eliminado (línea 80) | Query completo sin uso de resultado | Calidad | 162 pass | OK | Restaurar código |
| 2026-07-19 | `models/event.py` | Performance | Índice compuesto `idx_events_spike_risk` | Queries de spike sin índice optimizado | Performance | 162 pass | OK | Drop index |
| 2026-07-19 | `models/cop.py` | Performance | Índice compuesto `idx_incidents_status_risk` | Queries de hotzones sin índice | Performance | 162 pass | OK | Drop index |
| 2026-07-19 | `models/cop.py` | Performance | Índice compuesto `idx_incidents_type_status` | Queries de filtrado sin índice | Performance | 162 pass | OK | Drop index |

---

### Fase 5 — Resiliencia y Fault Tolerance (Commit 7)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `redis_cache.py` | Resiliencia | Error handling completo en todas las operaciones Redis | Cada operación podía crashear la app | RSK-005 | 162 pass | OK | Revertir try/except |
| 2026-07-19 | `redis_cache.py` | Resiliencia | Connection timeout + retry config | Sin timeouts en conexión Redis | RSK-005 | 162 pass | OK | Revertir config |
| 2026-07-19 | `redis_cache.py` | Resiliencia | Graceful degradation (returns None/[]) | App crasheaba si Redis caía | RSK-005 | 162 pass | OK | Revertir defaults |
| 2026-07-19 | `cnat_service.py` | Resiliencia | try/except en fetch_eventos | Crash en HTTP error de CNAT | RSK-007 | 162 pass | OK | Revertir try/except |
| 2026-07-19 | `cnat_service.py` | Resiliencia | try/except en fetch_historial_tsunami | Crash en HTTP error de CNAT | RSK-007 | 162 pass | OK | Revertir try/except |
| 2026-07-19 | `cnat_service.py` | Resiliencia | JSON parse error handling | Crash en respuesta malformada | RSK-007 | 162 pass | OK | Revertir handling |
| 2026-07-19 | `noticias_service.py` | Resiliencia | Error handling en _parse_feed | Crash en feed RSS malformado | RSK-007 | 162 pass | OK | Revertir handling |
| 2026-07-19 | `noticias_service.py` | Resiliencia | Error handling en fetch_noticias | Crash en HTTP error | RSK-007 | 162 pass | OK | Revertir handling |
| 2026-07-19 | `noticias_service.py` | Resiliencia | Error handling en fetch_fuentes | Crash en HTTP error | RSK-007 | 162 pass | OK | Revertir handling |
| 2026-07-19 | `kafka_producer.py` | Resiliencia | Thread safety (Lock) en producer | Variable global accedida sin lock | RSK-004 | 162 pass | OK | Remover Lock |
| 2026-07-19 | `kafka_producer.py` | Resiliencia | Stale reference fix (_producer = None on error) | Objeto stale se reutilizaba tras fallo | RSK-004 | 162 pass | OK | Revertir fix |
| 2026-07-19 | `kafka_producer.py` | Observabilidad | flush_producer logging en errores | Errores silenciados en flush | Observabilidad | 162 pass | OK | Quitar logging |
| 2026-07-19 | `health.py` | Observabilidad | Connection pool status en health check | Sin visibility del pool | Observabilidad | 162 pass | OK | Remover check |
| 2026-07-19 | `health.py` | Resiliencia | Timeout en futures (5s) | Sin timeout, health check podía colgar | RSK-001 | 162 pass | OK | Remover timeout |

---

### Fase 6 — Observabilidad y Monitoreo (Commit 8)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `logging_config.py` | Observabilidad | JSON structured logging en producción | Logs en plain text no parseables | Observabilidad | 162 pass | OK | Revertir formato |
| 2026-07-19 | `logging_config.py` | Observabilidad | Request ID en logs (mejorado) | Correlation ID no visible en todos los logs | Observabilidad | 162 pass | OK | Revertir filtro |
| 2026-07-19 | `core/metrics.py` | Observabilidad | MetricsCollector thread-safe (nuevo) | Sin sistema de métricas | Observabilidad | 162 pass | OK | Eliminar archivo |
| 2026-07-19 | `main.py` | Observabilidad | Request metrics middleware | Sin métricas de requests | Observabilidad | 162 pass | OK | Comentar middleware |
| 2026-07-19 | `nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py` | Observabilidad | Pipeline metrics (Kafka) | Sin métricas de pipeline | Observabilidad | 162 pass | OK | Remover métricas |
| 2026-07-19 | `ingestion_service.py` | Observabilidad | Ingestion metrics | Sin métricas de ingesta | Observabilidad | 162 pass | OK | Remover métricas |
| 2026-07-19 | `routes/admin.py` | Monitoreo | Admin stats endpoint (nuevo) | Sin endpoint de métricas | Observabilidad | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `routes/admin.py` | Monitoreo | Admin pipeline status | Sin visibilidad de pipeline | Observabilidad | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `routes/admin.py` | Monitoreo | Admin audit recent | Sin acceso rápido a auditoría | Observabilidad | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `routes/admin.py` | Monitoreo | Admin stats reset | Sin capacidad de reset de métricas | Observabilidad | 162 pass | OK | Eliminar endpoint |

---

### Fase 7 — Backup y Recovery (Commit 9–10)

| Fecha | Archivo | Tipo | Descripción | Razón | Riesgo mitigado | Test | Resultado | Reversión |
|-------|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| 2026-07-19 | `scripts/backup.sh` | Recovery | Script de backup PostgreSQL con pg_dump + gzip | Sin backup automatizado | RSK-002 | N/A | Creado | Eliminar script |
| 2026-07-19 | `scripts/restore.sh` | Recovery | Script de restore con confirmación interactiva | Sin procedure de restore | RSK-002 | N/A | Creado | Eliminar script |
| 2026-07-19 | `routes/admin.py` | Data export | Endpoint exportación events (JSON/CSV) | Sin exportación de datos | RSK-002 | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `routes/admin.py` | Data export | Endpoint exportación alerts | Sin exportación de alertas | RSK-002 | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `routes/admin.py` | Monitoring | Endpoint estado de backups | Sin visibilidad de backups | RSK-002 | 162 pass | OK | Eliminar endpoint |
| 2026-07-19 | `core/config.py` | Config | BACKUP_DIR + BACKUP_RETENTION_DAYS configurados | Sin configuración de retención | RSK-002 | 162 pass | OK | Revertir config |

---

## 3. Resultados Acumulados

### Seguridad (Antes → Después)

| Métrica | Antes | Después | Cambio |
|---------|-------|---------|--------|
| Bandit HIGH | 4 | 0 | ✅ -100% |
| Bandit MEDIUM | 1 | 0 | ✅ -100% |
| Bandit LOW | 31 | 30 | ✅ -3% |
| pip-audit fixable | 34 | 0 | ✅ -100% |
| Ruff errors | 174 | 0 | ✅ -100% |

### Testing (Antes → Después)

| Métrica | Antes | Después | Cambio |
|---------|-------|---------|--------|
| Pytest passed | 162 | 162 | ✅ Sin regresiones |
| Pytest skipped | 3 | 3 | ✅ Sin cambio |
| Pytest warnings | 51 | 30 | ✅ -41% |

### Infraestructura (Antes → Después)

| Métrica | Antes | Después | Cambio |
|---------|-------|---------|--------|
| Health checks | 3 (DB, Redis, Kafka) | 4 (+pool) + live/ready | ✅ +33% |
| Admin endpoints | 0 | 4 (stats, pipeline, audit, export) | ✅ +4 |
| Backup scripts | 0 | 2 (backup, restore) | ✅ +2 |
| Structured logging | Texto plano | JSON (producción) | ✅ |
| Rate limiting | No registrado | Registrado globalmente | ✅ |

---

## 4. Commits en Chronología

```
2611aac  chore: initial commit with security and code quality fixes
  └─ Fase 0.5: git init, token.txt, contraseñas, ruff auto-fix

<hash>   style: apply ruff auto-formatting (131 files)
  └─ Fase 0.5: 131 fixes de formato

6bae233  security: fix all HIGH/MEDIUM bandit findings and update dependencies
  └─ Fase 1: pickle, httpx, md5, imports, requirements update, dev requirements

452dd5c  security: enable rate limiting, enhance security headers, integrate security scanning in CI
  └─ Fase 2: rate limit, headers, CI security

<hash>   feat: add correlation ID, content hash, pipeline trace ID, audit logging improvements
  └─ Fase 3: correlation ID, content hash, pipeline trace, risk engine versioning, audit

<hash>   perf: add query limits, dashboard dedup, composite indexes, remove dead code
  └─ Fase 4: limits, dedup, indexes, dead code removal

<hash>   resilience: add Redis error handling, CNAT error handling, noticias error handling, Kafka thread safety
  └─ Fase 5: error handling, graceful degradation, thread safety

<hash>   feat: add JSON structured logging, MetricsCollector, request metrics, admin endpoints
  └─ Fase 6: structured logging, metrics, admin API

<hash>   feat: add backup scripts, data export endpoints, retention config
  └─ Fase 7: backup/restore, export, retention
```

---

## 5. Verificación de No Regresión

| Comando | Resultado |
|---------|-----------|
| `pytest -v --tb=short` | 162 passed, 3 skipped |
| `ruff check app/` | 0 errors |
| `bandit -r app/ -ll` | 0 HIGH/MEDIUM |
| `pip-audit --fix` | 0 fixable |

**Conclusión:** Todos los cambios fueron verificados con la suite completa de tests y análisis estático antes de cada commit. Sin regresiones detectadas.
