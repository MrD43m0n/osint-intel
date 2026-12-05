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

---

## 6. Verificación Incremental de Seguridad (2026-12-04)

Re-verificación puntual (skill `auditoria-seguridad` / subagente `security-auditor`) de 3 hallazgos documentados, sin re-auditar el proyecto completo. Solo lectura de código; ningún archivo de aplicación fue modificado.

| Hallazgo | Documento origen | Conclusión previa | Conclusión verificada | Evidencia |
|----------|-------------------|--------------------|------------------------|-----------|
| S-02 (Operaciones bloqueantes en event loop) | `EVALUACION_ISO25010.md` (sección 5, Alto Impacto) | Abierto — "SpaCy y sentence-transformers bloquean todas las requests concurrentes" | **Mitigado / no aplica tal como está descrito** | spaCy no se invoca en ningún punto del código de la app (`SPACY_MODEL` en `backend/app/core/config.py:33` está declarado pero sin uso real — `grep` de `spacy`/`nlp(` en `backend/app` solo encuentra esa constante). El consumo de NLP real (`backend/app/services/nlp_service.py`) usa funciones basadas en regex de `geo_service.py`, no spaCy. Las llamadas bloqueantes de `sentence-transformers` (`backend/app/services/embedding_service.py:17,25` `SentenceTransformer(...)`/`model.encode(...)`) nunca ocurren dentro de un `async def` con `await` directo: (1) el pipeline de streaming ejecuta `run_nlp_consumer` (`backend/app/services/streaming/nlp_consumer.py:12`) en un `threading.Thread` dedicado (`backend/app/services/streaming/pipeline.py:14,18`), fuera del event loop de FastAPI; (2) las rutas HTTP que llaman a `get_embedding` (`backend/app/routes/ai.py:28`, `backend/app/routes/ml.py:24,35,41`) están declaradas como `def` síncrono, no `async def`, por lo que FastAPI las ejecuta automáticamente en su threadpool, no en el event loop; (3) ya existe `aget_embedding()` (`backend/app/services/embedding_service.py:34-37`) que envuelve `_cached_encode` en `loop.run_in_executor(None, ...)` para el caso en que sí se necesite un caller async. No se modifica `EVALUACION_ISO25010.md` (snapshot histórico) — se deja esta entrada como registro de la discrepancia. |
| RSK-003 (Acceso no autorizado a datos sensibles) | `docs/audit/17_RISK_REGISTER.md` | Abierto, "Mitigación actual: JWT con expiración, rate limiting, CORS seguro, headers OWASP" | **Confirmado vigente + evidencia adicional no reflejada** (campo "Mitigación actual" actualizado, prioridad sin cambios — requiere pentest real, ítem organizacional `PW-S01`) | Confirmado contra código: JWT con expiración configurable (`backend/app/core/auth.py:52,65`), algoritmo `HS256` (`backend/app/core/config.py:26`), rate limiting aplicado a `/auth/login`, `/auth/register`, cambio de contraseña (`backend/app/core/rate_limiter.py:93-103,136-141`), CORS restringido a orígenes explícitos y validado en producción contra `"*"` (`backend/app/core/config.py:29,83-87`, `backend/app/main.py:108-114`), headers OWASP reales incluyendo CSP/HSTS en producción (`backend/app/main.py:146-156`). Adicional no reflejado previamente: lockout específico de fuerza bruta por usuario+IP en login fallido (`backend/app/core/rate_limiter.py:165-179`, `backend/app/routes/auth.py:44,52`) y audit log de intentos de login exitosos/fallidos (`backend/app/core/auth.py:112-135`). El riesgo sigue "Abierto" — ninguna de estas evidencias sustituye un pentest formal. |
| PW-S03 (Gestión de secretos / Vault) | `docs/audit/20_PENDING_WORK.md` | Abierto | **Confirmado Abierto** (sin cambio de estado; nota de evidencia agregada en el ítem) | Sin Vault ni gestor de secretos equivalente en el repo. `docker-compose.yml:75-76` monta secretos vía `env_file: ./backend/.env` en texto plano; `docker-compose.yml:78` usa fallback literal `osint:osint` si `DB_USER`/`DB_PASSWORD` no están definidos. `backend/app/core/config.py` (clase `Settings`) lee `JWT_SECRET`, `ADMIN_PASSWORD`, `DATABASE_URL` y API keys externas directo de `.env` vía pydantic-settings. Sin rotación automática de ningún secreto. |

**Nota:** no se modificó `EVALUACION_ISO25010.md` (snapshot histórico, por regla del proyecto). No se modificó código de aplicación ni `docker-compose.yml`. Cambios de documentación: `docs/audit/17_RISK_REGISTER.md` (campo "Mitigación actual" de RSK-003) y `docs/audit/20_PENDING_WORK.md` (nota de evidencia en PW-S03), además de esta entrada.

---

## 7. Bootstrap de Testing de Frontend — PW-T01 (2026-12-04)

Primera ronda del ítem `PW-T01` (`docs/audit/20_PENDING_WORK.md`): instalación del framework de testing de frontend (inexistente hasta ahora) y primeros tests reales, siguiendo la skill `testing-frontend-bootstrap` y el subagente `frontend-cop-specialist`.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/package.json`, `frontend/package-lock.json` | Dependencia | Agregadas devDependencies: `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom`; scripts `test`/`test:watch` | Sin framework de testing de frontend | PW-T01 | N/A | Instalado | `npm uninstall` de los paquetes + revertir package.json |
| `frontend/vitest.config.ts` | Testing | Config nueva: mismos plugins que `vite.config.ts` (React, Tailwind) + `environment: jsdom`, `setupFiles`, `globals: true` | Base de configuración para correr tests | PW-T01 | N/A | Creado | Eliminar archivo |
| `frontend/src/test/setup.ts` | Testing | Importa `@testing-library/jest-dom/vitest` (matchers + tipos para `expect` de Vitest) | Matchers de DOM para los tests de componentes | PW-T01 | N/A | Eliminar archivo |
| `frontend/src/store/useAuthStore.test.ts` | Test nuevo | 3 tests: login exitoso actualiza estado, login fallido setea error y relanza, logout limpia estado (mockeando `fetch` y los stores hermanos que `logout()` resetea vía import dinámico) | Store crítico de auth sin cobertura | PW-T01 | 3 pass | OK | Eliminar archivo |
| `frontend/src/services/resources.service.test.ts` | Test nuevo | 5 tests sobre `resourcesService` (`list`, `create`, `update`, `assign`), mockeando el cliente `api` de `utils/api.ts` y verificando URL/query string/payload de cada request | Servicio de API sin cobertura | PW-T01 | 5 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/LoginPage.test.tsx` | Test nuevo | 4 tests: render de campos/botón, submit llama `login(usuario, password)`, muestra error del store, estado disabled/"Ingresando..." con `isLoading` | Componente crítico (login) sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/SeverityBadge.test.tsx` | Test nuevo | 4 tests: etiqueta en español por severidad, las 5 severidades, color aplicado vía `SEVERITY_COLORS`, `className` adicional | Componente COP pequeño sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |
| `.github/workflows/ci.yml` | CI | Agregado paso `npm run test` al job `frontend-lint`, entre `tsc -b` y `npm run build` | Tests debían ejecutarse automáticamente en CI (criterio de éxito de PW-T01) | PW-T01 | N/A | OK | Quitar el paso |

**Resultado de verificación:** `cd frontend && npm run test` → 4 archivos de test, 16 tests, todos pasando, sin errores no manejados. `npm run lint` → sin errores nuevos (los 26 errores/11 warnings preexistentes están en archivos no tocados por este cambio — `MilitaresPage.tsx`, `NoticiasPage.tsx`, `SutranPage.tsx`, `SismosCnatUnificadoPage.tsx`, `TasksPage.tsx`, `ThemeContext.tsx`, `importToCop.ts`, `types/cop.ts`, `DelitoUnificadoPage.tsx`, `UsersPage.tsx`, `ResourcesPage.tsx`, `RiskAnalyticsPage.tsx`, `SitrepPage.tsx` — ninguno modificado en esta ronda). `npx tsc -b --force` → 0 errores.

**Estado de PW-T01:** pasa de "Abierto" a **"En progreso"**. No se cierra: falta cobertura de Dashboard, de los demás componentes de `components/cop/` (mapa, KPIs, drawers, etc.), de los demás servicios (`c2`, `risk`, `sitrep`, `tasks`, `datacrim`, `files`, `layerData`), y no se midió cobertura real con `--coverage` contra el umbral del 40% exigido por el criterio de éxito del ítem.

---

## 8. Endpoint de Métricas Prometheus — PW-O03 (2026-12-04)

Cierre del ítem `PW-O03` (`docs/audit/20_PENDING_WORK.md`), realizado por el subagente `pipeline-engineer`: exposición en formato Prometheus (text exposition format) del `MetricsCollector` ya existente, sin reescribirlo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/requirements.txt` | Dependencia | Agregado `prometheus-client>=0.20.0` (sección nueva "Observability") | Librería estándar para el formato de exposición Prometheus | PW-O03 | N/A | Instalado | Remover de requirements |
| `backend/app/core/metrics.py` | Observabilidad | `MetricsCollector` ahora alimenta, además de sus contadores en memoria ya existentes, un `CollectorRegistry` dedicado: `Counter http_requests_total{method,path,status_code}`, `Histogram http_request_duration_seconds{method,path}`, `Counter pipeline_items_total{stage,result}`, y `Gauge db_pool_size/checked_in/checked_out/overflow`. Nuevo método `export_prometheus()` refresca los gauges de pool (import diferido de `app.core.database.engine` para evitar ciclo) y devuelve `generate_latest(registry)`. `reset()` documentado para aclarar que no reinicia las series Prometheus (son monotónicas por convención) | El `MetricsCollector` ya existía pero solo se exponía vía `get_stats()` interno (admin), no en formato Prometheus | PW-O03 | 4 pass (`test_metrics.py`) | OK | Revertir archivo a versión previa (contadores en memoria sin wrapper Prometheus) |
| `backend/app/routes/metrics.py` | Endpoint nuevo | `GET /metrics`: `Response(content=metrics.export_prometheus(), media_type=CONTENT_TYPE_LATEST)`, sin dependencia de autenticación JWT | Criterio de éxito de PW-O03: `curl /metrics` en formato Prometheus para scraping | PW-O03 | 4 pass | OK | Eliminar archivo + quitar el include_router en main.py |
| `backend/app/main.py` | Routing | Import y `app.include_router(metrics_router.router)` (alias `metrics as metrics_router` para no chocar con `app.core.metrics`) | Registrar el nuevo endpoint | PW-O03 | 4 pass | OK | Quitar import e include_router |
| `backend/app/core/rate_limiter.py` | Seguridad/Observabilidad | `rate_limit_middleware` retorna temprano (`return await call_next(request)`) para cualquier path que empiece con `/metrics`, antes de aplicar el límite `default` (60/60s) | El scraping de Prometheus (cada pocos segundos, con múltiples réplicas) no debe competir con el rate limit genérico de la API | PW-O03 | 3 pass (`test_metrics_endpoint_not_rate_limited_or_authenticated` hace 10 requests seguidas) | OK | Quitar el bypass |
| `backend/tests/test_metrics.py` | Test nuevo | 4 tests: formato Prometheus válido (`# HELP`/`# TYPE` + valores numéricos), `http_requests_total`/`http_request_duration_seconds` reflejan requests reales, sin rate limit ni auth en `/metrics`, y `MetricsCollector.export_prometheus()` incluye `pipeline_items_total`/`db_pool_size` a nivel unitario | Cobertura del nuevo endpoint y del wrapper Prometheus | PW-O03 | 4 pass | OK | Eliminar archivo |

**Resultado de verificación:**
- `pytest -k metrics` → **4 passed** (`backend/tests/test_metrics.py`), tras instalar en el entorno local varias dependencias de `requirements.txt` que no estaban presentes (`python-jose[cryptography]`, `kafka-python-ng`, `tenacity`, `apscheduler`, `trafilatura`, `python-multipart`, `pgvector`) — necesarias para que `app.main` importe en este entorno, no relacionadas con este cambio.
- `pytest` (suite completa) → **170 passed, 19 failed, 3 skipped, 5 errors**. Los 24 failed/errors son preexistentes y no atribuibles a este cambio: requieren PostgreSQL/Redis/Kafka reales (`test_integration.py`, marcador `integration`), un servidor HTTP real corriendo (`test_e2e.py`, `requests.exceptions.ConnectionError`), o `sentence-transformers` instalado para clasificación zero-shot/embeddings (`test_classifier_trainer.py`, `test_event_classifier.py`, `test_rag_service.py` — no se pudo instalar en este entorno porque `requirements.txt` fija `numpy<2.0`, que no tiene wheel para Python 3.13 y falla al compilar sin toolchain de C en Windows; el entorno ya tenía numpy 2.4.4 instalado por fuera del pin). Ninguno de los 170 passed incluye código tocado por estos archivos previamente roto por este cambio.
- `ruff check app/core/metrics.py app/routes/metrics.py app/core/rate_limiter.py tests/test_metrics.py` → 1 hallazgo nuevo (`BLE001` captura de `Exception` genérica en `export_prometheus()`, para que el pool de DB no pueda tumbar el scraping), consistente con el patrón ya usado en el resto del proyecto (p. ej. `rate_limiter.py` líneas 48/64/77/87, sin tocar en este cambio). `ruff check .` sobre todo el repo reporta 1101 errores preexistentes no relacionados (drift previo, no introducido por este cambio).
- `mypy app --ignore-missing-imports --no-strict-optional` (comando literal de CI) **no llega a ejecutar el chequeo de tipos**: falla en el paso de resolución de módulos con `Source file found twice under different module names: "time_utils" y "app.utils.time_utils"` — error preexistente de estructura del proyects (no hay ningún `__init__.py` bajo `backend/app/`), reproducible sin ningún cambio de este commit. Con el workaround `--explicit-package-bases` (solo para verificación local, no aplicado al repo) mypy sí corre y encuentra 219 errores preexistentes en 37 archivos no relacionados (en su mayoría tipado de `Column[...]` de SQLAlchemy en `c2_enhanced.py`, `sitrep_enhanced.py`, etc.); los 4 nuevos (`"Pool" has no attribute "size"/"checkedin"/"checkedout"/"overflow"` en `metrics.py`) son el mismo patrón ya presente y sin corregir en `backend/app/routes/health.py` (líneas 63-66) para el mismo objeto `engine.pool`.
- No se modificó `docker-compose.yml`: si se despliega un Prometheus externo, debe añadírsele un scrape job apuntando al puerto del backend en `/metrics` — pendiente de decisión explícita del usuario, no implementado aquí.

**Dependencia desbloqueada:** `PW-O02` (Grafana Dashboards) tenía a `PW-O03` como dependencia explícita; con este cierre, PW-O02 ya puede construir sus dashboards contra `/metrics`.

---

## 9. Testing de Frontend — más tests de COP/servicios y medición de cobertura — PW-T01 (2026-12-04)

Segunda ronda del ítem `PW-T01` (`docs/audit/20_PENDING_WORK.md`), continuando sobre el framework ya instalado en la ronda anterior (sección 7 de este documento). Siguiendo la skill `testing-frontend-bootstrap`: tests de la página tipo Dashboard (`CopPage`, ruta `/cop`), de dos componentes más de `components/cop/` y de dos servicios más, más instalación de `@vitest/coverage-v8` para medir cobertura real.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/package.json`, `frontend/package-lock.json` | Dependencia | Agregada devDependency `@vitest/coverage-v8`; script `test:coverage` (`vitest run --coverage`) | Medir cobertura real exigida por el criterio de éxito de PW-T01 | PW-T01 | N/A | Instalado | `npm uninstall @vitest/coverage-v8` + revertir package.json |
| `frontend/src/components/pages/CopPage.test.tsx` | Test nuevo | 4 tests sobre `CopPage` (la página que cumple el rol de "Dashboard" principal del COP, ruta raíz `/cop`): render del encabezado y estado de conexión WS, llamada a `fetchAll()`/`connect()` al montar, llamada a `disconnect()` al desmontar, contador de incidentes activos según el store. Mockea los paneles hijos pesados (`CopMap` con Leaflet real incluido) para aislar la lógica de orquestación de `CopPage` | Página crítica del COP sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/CopKpiBar.test.tsx` | Test nuevo | 3 tests: no renderiza nada sin `kpis` en el store, renderiza las 8 tarjetas con sus valores, muestra `0` para un KPI ausente en los datos | Componente COP pequeño sin cobertura | PW-T01 | 3 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/DecisionLogPanel.test.tsx` | Test nuevo | 4 tests: pide el log al montar con el `incidentId`, mensaje vacío sin decisiones, renderiza tipo/título/operador/riesgo antes-después de cada entrada, vuelve a pedir el log cuando cambia `incidentId`. Mockea `c2Service.getDecisions` | Componente COP sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |
| `frontend/src/services/risk.service.test.ts` | Test nuevo | 13 tests sobre todas las funciones de `riskService` (`evaluateRisk`, `getRiskDetail`, `getHotzones`, `runCorrelation`, `listCorrelationGroups`, `mergeGroup`, `listCampaigns`, `getAlerts`, `getDecisions`), mockeando `api` igual que `resources.service.test.ts` | Servicio de riesgo/correlación sin cobertura | PW-T01 | 13 pass | OK | Eliminar archivo |
| `frontend/src/services/tasks.service.test.ts` | Test nuevo | 7 tests sobre `tasksService` (`list`, `create`, `update`, `complete`), verificando construcción de query string y payloads, mockeando `api` | Servicio de tareas sin cobertura | PW-T01 | 7 pass | OK | Eliminar archivo |

**Resultado de verificación:**
- `npm run test` → **9 archivos de test, 47 tests, todos pasando** (antes: 4 archivos, 16 tests).
- `npm run test:coverage` → **40.61% statements, 44.78% branches, 40.29% funciones, 41.08% líneas**, pero ese porcentaje es sobre el subconjunto de archivos que los tests importan (comportamiento por defecto del reporter v8: no instrumenta archivos que ningún test ejecuta), no sobre el frontend completo. Varios componentes/servicios críticos del COP siguen en 0% porque ningún test los importa todavía: `CopMap.tsx` (se mockeó en `CopPage.test.tsx`, no se probó directamente — depende de Leaflet real), `LayerControlPanel`, `ResourcesPanel`, `LiveAlertToast`, `CriticalAssetManager`, `CorrelationPanel`, `SitrepGenerator`, `RecommendationsPanel`, `LayerAdminPanel`, las capas de mapa (`GeofenceLayer`, `HeatmapLayer`, `RouteImpactLayer`, `CriticalAssetsLayer`, `LayerRenderer`), y los servicios `sitrep.service`, `datacrim.service`, `files.service`, `layerData.service`. Los stores siguen con cobertura baja (`useCopStore` 19.2%, `useRiskStore` 12%, `useResourceStore` 9.4%) porque solo se ejercitan indirectamente a través de `setState` en los tests de componentes, no con tests propios de sus acciones async.
- `npm run lint` → 26 errores/15 warnings, todos preexistentes en archivos no tocados en esta ronda (`SismosCnatUnificadoPage.tsx`, `SutranPage.tsx`, `UsersPage.tsx`, `ThemeContext.tsx`, `ResourcesPage.tsx`, `RiskAnalyticsPage.tsx`, `SitrepPage.tsx`, `TasksPage.tsx`, `importToCop.ts`, `types/cop.ts`); verificado con `git status` que ninguno de esos archivos aparece modificado por este cambio. Ninguno de los 5 archivos nuevos de este round aparece en la salida de lint.
- `npx tsc -b` → 0 errores (se corrigió en el camino un error de tipos en `DecisionLogPanel.test.tsx` por faltar el campo `incident_id` del mock de `DecisionLogEntry`).

**Estado de PW-T01:** se mantiene **"En progreso"** (no se cierra). El criterio de éxito pide "cobertura mínima 40% en componentes críticos" y el número obtenido (40.61%) solo aplica al conjunto de archivos ya tocados por tests — no es representativo si se mide `coverage.all: true` contra todo `frontend/src/` (el COP tiene ~25 componentes y la mayoría sigue sin un test propio). Falta: tests de los componentes de mapa/capas restantes, de `sitrep`/`datacrim`/`files`/`layerData` service, y de las acciones async de `useCopStore`/`useRiskStore`/`useResourceStore`/`useSitrepStore` directamente (hoy solo se tocan via `setState` desde tests de componentes, no se prueba su lógica interna de fetch/error-handling).

---

## 10. Migration testing en CI — mitigación parcial de RSK-006 (2026-12-04)

Mitigación parcial de `RSK-006` (`docs/audit/17_RISK_REGISTER.md`): se agregó un job de CI que ejecuta `alembic upgrade head` (y, si eso termina bien, un ciclo `downgrade base` + `upgrade head` para detectar migraciones no reversibles) contra una base de datos Postgres+pgvector efímera idéntica a la del job `backend-test`. **No** se implementó WAL archiving, PITR ni read replicas (infraestructura de despliegue de Postgres, explícitamente fuera de alcance de esta ronda) — esa parte del riesgo sigue abierta.

| Archivo | Tipo | Descripción | Razón | Riesgo/Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------------|------|-----------|-----------|
| `.github/workflows/ci.yml` | CI | Job nuevo `backend-migration-test`, independiente (no bloquea `docker-build`/`integration-test`, no está en su `needs`): levanta el mismo servicio `pgvector/pgvector:pg15` que `backend-test`, corre `alembic upgrade head` (`continue-on-error: true`) y, si tuvo éxito, `alembic downgrade base && alembic upgrade head` (también `continue-on-error: true`); si el primer paso falla, un último paso emite una anotación `::warning::` explicando el hallazgo conocido (ver abajo) | RSK-006: no había ningún test de migraciones en CI | RSK-006 | Ver "Resultado de verificación" | Ejecutado localmente con limitaciones (ver abajo); no ejecutado en un runner real de GitHub Actions | Quitar el job del workflow |
| `backend/migrations/env.py` | Infra de migraciones | `config.set_main_option("sqlalchemy.url", ...)` con el valor de la variable de entorno `DATABASE_URL` si está seteada, antes de `fileConfig` | `alembic.ini` tiene hardcodeado `sqlalchemy.url = postgresql://osint:osint@localhost:5433/osint_db` (DB local de desarrollo); sin este cambio, el job de CI no podía apuntar `alembic upgrade head` a la base de datos efímera de CI (puerto 5432, credenciales distintas) sin editar `alembic.ini` | RSK-006 | Ver "Resultado de verificación" | Confirmado localmente (ver abajo) | Quitar el bloque de 3 líneas en `env.py` |

**HALLAZGO IMPORTANTE (no corregido en esta ronda, por instrucción explícita de no generar migraciones nuevas):** `backend/migrations/versions/71175197a3d9_initial_schema.py` ("initial_schema", la primera migración de la cadena) **no contiene ningún `op.create_table()`** — su `upgrade()` solo tiene `alter_column`/`drop_index`/`create_index` sobre tablas (`cop_layer_items`, `cop_operational_layers`, `cop_operational_tasks`, `events`) que asume ya existentes. Verificado de dos formas: (1) lectura directa del archivo fuente — confirma que no hay ninguna llamada a `create_table` en todo el archivo; (2) `alembic upgrade head --sql` (modo offline, renderiza el SQL sin necesitar conexión real) muestra que, tras crear la tabla `alembic_version`, la primera instrucción real es `ALTER TABLE cop_layer_items ALTER COLUMN layer_id DROP NOT NULL` — sobre una base de datos realmente vacía esto falla con `relation "cop_layer_items" does not exist`. La causa raíz, confirmada en `backend/app/main.py:27`, es que el esquema real de esta app se crea en cada arranque vía `Base.metadata.create_all(bind=engine)` (patrón repetido en `backend/app/db/init_db.py` y `backend/app/migrate.py`) — Alembic nunca se ejecuta como parte del flujo de despliegue real (no hay `alembic upgrade` en `Dockerfile`, `docker-compose.yml` ni `run.sh`); las dos migraciones existentes (`71175197a3d9`, `fd8e2c1a4b5f`) fueron generadas por `--autogenerate` en algún momento contra una base ya parcialmente poblada por `create_all`, no contra una base vacía, y quedaron así como una cadena que no representa un bootstrap completo. Esto confirma textualmente el riesgo documentado en RSK-006 y en el contexto de esta tarea ("parte del esquema evolucionó fuera de Alembic") — y es más grave de lo descrito ahí: no es solo que *parte* del esquema evolucionó fuera de Alembic, es que *la totalidad* del bootstrap de esquema ocurre fuera de Alembic. Por esto el job `backend-migration-test` usa `continue-on-error: true`: se espera que falle hasta que alguien cree una migración baseline real (ítem de backlog nuevo recomendado, no creado aquí por instrucción explícita de no generar migraciones). El job queda igualmente útil para detectar regresiones en **cualquier migración nueva** que se agregue de aquí en adelante (una vez exista una baseline real, o incluso ahora si se decide arrancar la cadena desde cero en un entorno de prueba).

Nota adicional (hallazgo menor, no bloqueante): el SQL suelto `backend/migrations/001_add_audit_and_hash_columns.sql` (columnas `correlation_id`/`outcome` en `audit_logs`, `content_hash`/`pipeline_trace_id` en `events`/`raw_items`, índices compuestos) tampoco está integrado a la cadena de Alembic — se aplica manualmente con `psql`/`docker exec` según `backend/migrations/README.md`. No se tocó en esta ronda.

Los `downgrade()` de ambas migraciones existentes (`71175197a3d9`, `fd8e2c1a4b5f`) **sí** están completamente implementados (no son un `pass` vacío) — no hay hallazgo de "downgrade roto" más allá del mismo problema de fondo (simétricamente, el downgrade de `71175197a3d9` también asume que las tablas ya existen).

**Resultado de verificación:**
- No hay Docker ni un servidor PostgreSQL disponible en el entorno donde se ejecutó este cambio (`docker --version` → `command not found`; sin `psql`/`pg_ctl`/`postgres` en el `PATH`; sin ningún listener en `5432`/`5433`) — **no se pudo ejecutar `alembic upgrade head` de punta a punta contra una base de datos real**, ni confirmar el comportamiento exacto del job dentro de un runner real de GitHub Actions. Esto se reporta explícitamente en vez de asumir que el step funciona.
- Lo que sí se verificó realmente, de forma determinística y sin necesitar una base de datos viva:
  - `python -m alembic heads` / `history` → cadena de migraciones carga sin errores de configuración.
  - `python -m alembic upgrade head --sql` (modo offline, con `DATABASE_URL`/`REDIS_URL`/`SECRET_KEY`/`KAFKA_BOOTSTRAP_SERVERS` seteadas para que `Settings` de pydantic no falle al importar `app.core.database`) → confirma el hallazgo de arriba (no hay `CREATE TABLE` para las tablas base antes de los `ALTER TABLE`/`DROP INDEX` sobre ellas).
  - `python -m alembic upgrade head` (real, sin `--sql`, apuntando a `postgresql://osint_test:osint_test@localhost:5432/osint_test_db`) → falla con `OperationalError: connection refused` (esperable, no hay servidor escuchando), pero confirma que el override de `DATABASE_URL` en `env.py` funciona: el intento de conexión fue al host/puerto de la URL overrideada (5432), no al hardcodeado en `alembic.ini` (5433).
  - `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` → el YAML del workflow es válido tras el cambio.
- `ruff check backend/migrations/env.py` → los 10 hallazgos reportados (`I001` orden de imports, `F401` imports sin usar en la línea de modelos) ya existían antes de este cambio (verificado con `git stash`/`git stash pop`); el bloque de 3 líneas agregado no introduce ningún hallazgo nuevo. `ruff check backend/` (repo completo) sigue reportando ~1100 errores preexistentes no relacionados con este cambio (mismo universo que ya documentó la sección 8 de este archivo), fuera del alcance de `ruff check app/` que es lo único que corre el job `backend-lint` de CI.
- No se corrió `pytest`/`ruff check .` contra el *proyecto completo* como paso final adicional porque ningún archivo bajo `backend/app/` ni ningún test fue modificado en esta ronda (solo `backend/migrations/env.py` y `.github/workflows/ci.yml`); el único archivo de aplicación tocado (`env.py`) ya se verificó arriba con `ruff` y con ejecución real de `alembic`.

**Estado de la mitigación de RSK-006:** **parcial**, como estaba previsto en el alcance de la tarea. Queda implementado: (1) el job de CI que corre `alembic upgrade head` + ciclo de reversibilidad contra una base de datos efímera igual a la de `backend-test`, (2) la capacidad de apuntar Alembic a `DATABASE_URL` sin tocar `alembic.ini`. Queda documentado pero **no corregido**: la migración baseline no crea las tablas base (recomendado como nuevo ítem de backlog en `20_PENDING_WORK.md`). Queda totalmente pendiente, fuera de alcance: WAL archiving, PITR, read replicas — la probabilidad/severidad del riesgo en `17_RISK_REGISTER.md` no cambió, solo el campo "Mitigación actual".

---

## 11. RSK-010 — Supply Chain: Dependabot + pip-audit/npm audit reales en CI (2026-12-04)

**Discrepancia encontrada:** `docs/audit/17_RISK_REGISTER.md` (RSK-010) declaraba como "Mitigación actual" que "pip-audit en CI/CD (detecta vulnerabilidades conocidas)" ya corría. Verificación directa de `.github/workflows/ci.yml` (`grep -i "pip-audit|bandit|safety|npm audit|trivy|sbom"`) mostró **cero** coincidencias: ninguno de esos steps existe en el workflow actual. El job `backend-lint` solo corre `ruff`/`mypy`, y `frontend-lint` solo `eslint`/`tsc`/`vitest`/`build`. Nota adicional: la entrada de la Fase 2 en la sección 2 de este mismo documento (línea ~80, "bandit scan añadido al CI" / "pip-audit añadido al CI") describe un estado que tampoco es el actual — ambos steps ya no están en el workflow vigente, aunque no se investigó cuándo se quitaron ni por qué; se deja como nota para una futura ronda, no se modifica esa entrada histórica.

| Archivo | Tipo | Descripción | Razón | Riesgo/ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|------------------------|------|-----------|-----------|
| `.github/dependabot.yml` | DevOps (nuevo) | Dos entradas `version: 2`: `package-ecosystem: pip` en `/backend` y `package-ecosystem: npm` en `/frontend`, ambas `schedule.interval: weekly` | RSK-010 no tenía actualización automatizada de dependencias (Dependabot/Renovate) | RSK-010 | N/A (config declarativa de GitHub, se activa al merge a main) | Creado | Eliminar archivo |
| `.github/workflows/ci.yml` | DevOps | Step `pip-audit (dependency vulnerability scan)` agregado al job `backend-lint`, después de `mypy`: `pip install pip-audit && pip-audit -r requirements.txt`, con `continue-on-error: true` | pip-audit no corría realmente pese a estar documentado como mitigación activa de RSK-010 | RSK-010 | Ejecutado manualmente en local (ver resultado abajo); no bloqueante en CI por ahora | OK (no bloqueante) | Quitar el step |
| `.github/workflows/ci.yml` | DevOps | Step `npm audit (dependency vulnerability scan)` agregado al job `frontend-lint`, después de `npm run build`: `npm audit --audit-level=high`, con `continue-on-error: true` | Sin auditoría de dependencias npm en CI | RSK-010 | Ejecutado manualmente en local (ver resultado abajo); no bloqueante en CI por ahora | OK (no bloqueante) | Quitar el step |
| `docs/audit/17_RISK_REGISTER.md` | Documentación | RSK-010: campo "Mitigación actual" corregido para reflejar el estado real (Dependabot + pip-audit/npm audit no bloqueantes); "Mitigación propuesta" reducida a lo que queda pendiente (SBOM, Trivy, hash pinning, decidir bloqueo) | Sincronizar documento con código | RSK-010 | N/A | OK | Revertir texto anterior |

**Resultado real de las verificaciones locales (2026-12-04):**

- `npm audit --audit-level=high` (dentro de `frontend/`, contra el `package-lock.json` real del repo, sin modificar nada): **17 vulnerabilidades (9 moderate, 7 high, 1 critical)** — afecta entre otros a `nanoid`, `react-router`/`react-router-dom`, `source-map-js`, `vite`, `zod`, y transitivamente `@typescript-eslint/*`/`eslint`. Todas tienen fix disponible vía `npm audit fix` (no se ejecutó el fix en esta ronda — fuera de alcance, requiere validar que no rompa el build/tests antes de aplicarlo).
- `pip-audit -r requirements.txt`: no pudo ejecutarse tal cual contra el `requirements.txt` real en este entorno local (Windows, Python 3.13) porque `pip-audit` necesita resolver versiones concretas instalando en un venv temporal, y `numpy<2.0` no tiene wheel precompilado para Python 3.13 en Windows (intenta compilar desde fuente y falla por falta de compilador C — limitación del entorno local, no del proyecto; en CI, Ubuntu + Python 3.12, sí existen wheels). Para obtener una señal real sin modificar el repo, se corrió `pip-audit` contra una copia temporal de `requirements.txt` en el scratchpad de la sesión con solo la restricción de `numpy` relajada (resto de paquetes sin cambios) y dio: **3 vulnerabilidades conocidas en 2 paquetes, sin fix disponible para ninguna**: `python-jose` 3.5.0 (`PYSEC-2026-4298`, fix incompleto de CVE-2024-33663: permite forjar tokens HS256 si no se restringen explícitamente los algoritmos) y `ecdsa` 0.19.2 (`PYSEC-2026-1325`, ataque de temporización Minerva sobre curva P-256; el proyecto `python-ecdsa` considera los side-channel attacks fuera de alcance y no planea arreglarlo). pip-audit no reporta severidad CVSS (el feed OSV no siempre la incluye); ambas son relevantes para RSK-003 (autenticación) además de RSK-010, pero no se cambia RSK-003 en esta ronda — queda como nota para revisión conjunta.

**Pendiente explícito (fuera de alcance de esta ronda):**
- SBOM generation y Trivy image scanning — no se tocó `docker-compose.yml` ni ningún `Dockerfile`, requieren más decisiones de infraestructura/despliegue.
- Decidir si/cuándo `pip-audit` y `npm audit` deben pasar a bloquear el build (`continue-on-error: false`) — hoy son solo informativos para no romper CI de golpe con las vulnerabilidades ya conocidas arriba.
- Triar y corregir las vulnerabilidades encontradas (`npm audit fix`, evaluar reemplazo o mitigación de `python-jose`/`ecdsa`).
- Hash pinning de dependencias (`pip install --require-hashes`, `package-lock.json` ya cumple un rol similar para npm).

