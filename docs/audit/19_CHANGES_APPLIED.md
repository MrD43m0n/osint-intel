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

---

## 12. Testing de Frontend — acciones async de los stores Zustand (useCopStore/useRiskStore/useResourceStore) — PW-T01 (2026-12-05)

Tercera ronda del ítem `PW-T01` (`docs/audit/20_PENDING_WORK.md`), continuando sobre el framework ya instalado (secciones 7 y 9 de este documento). Esta ronda se enfocó en el hueco señalado explícitamente en el cierre de la ronda anterior: los stores `useCopStore`, `useRiskStore` y `useResourceStore` solo se ejercitaban indirectamente (vía `setState` desde tests de componentes) y nunca se probaba directamente su lógica de fetch/error-handling ni sus acciones de escritura.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/store/useCopStore.test.ts` | Test nuevo | 8 tests sobre `useCopStore`: `fetchKpis` exitoso actualiza `kpis`/`lastUpdated`, `fetchKpis` con error de red no lanza excepción y deja `kpis` sin cambios, `fetchIncidents` exitoso actualiza `incidents` y apaga `isLoading`, `fetchIncidents` con error de red setea `error` y apaga `isLoading`, `fetchIncidents` envía los filtros activos del store al servicio, `createCriticalAsset` exitoso agrega el activo creado a la lista, `createCriticalAsset` con error de red no lanza excepción, `reset()` devuelve el store a su estado inicial. Mockea `c2Service` completo con `vi.mock` | Store crítico del COP sin cobertura directa de sus acciones async | PW-T01 | 8 pass | OK | Eliminar archivo |
| `frontend/src/store/useRiskStore.test.ts` | Test nuevo | 8 tests sobre `useRiskStore`: `evaluateRisk` exitoso mapea la respuesta del servicio (incluida la transformación de `signals` de objeto a array) y apaga `isLoading`, `evaluateRisk` con error de red setea `error` sin excepción no controlada, `fetchHotzones` exitoso usa el `minRisk` del filtro por defecto, `fetchHotzones` con error de red no lanza excepción, `fetchCampaigns` exitoso actualiza `campaigns`, `runCorrelation` exitoso devuelve `true`, `runCorrelation` con error de red devuelve `false` sin lanzar excepción, `reset()` vuelve al estado inicial. Mockea `riskService` con `vi.mock` | Store de riesgo/correlación sin cobertura directa de sus acciones async | PW-T01 | 8 pass | OK | Eliminar archivo |
| `frontend/src/store/useResourceStore.test.ts` | Test nuevo | 9 tests sobre `useResourceStore`: `fetchResources` exitoso actualiza `resources` y apaga `isLoading`, `fetchResources` con error de red setea `error` sin excepción no controlada, `fetchResources` envía los filtros activos al servicio, `fetchNearby` exitoso/con error, `createResource` exitoso devuelve `true` y refresca `resources`, `createResource` con error de red devuelve `false` sin lanzar excepción, `assignResource` con `result.ok=true`/`false`, `reset()` vuelve al estado inicial. Mockea `resourcesService` con `vi.mock` | Store de recursos sin cobertura directa de sus acciones async | PW-T01 | 9 pass | OK | Eliminar archivo |

**Resultado de verificación:**
- `npm run test` → **12 archivos de test, 73 tests, todos pasando** (antes: 9 archivos, 47 tests).
- `npm run test:coverage` (comportamiento por defecto, sin `coverage.all`) → **49.31% statements, 50.5% branches, 49.25% funciones, 50.38% líneas**, pero — igual que en la ronda anterior — ese número es sobre el subconjunto de archivos que los tests importan, no sobre `frontend/src/` completo. Para obtener el número honesto exigido por el criterio de éxito ("cobertura mínima 40%... medida con `coverage.all: true`"), se probó temporalmente `coverage: { all: true, include: ["src/**/*.{ts,tsx}"] }` en `vitest.config.ts` (revertido después de medir, no quedó en el repo): el resultado real sobre todo `src/` es **10.86% statements (289/2659), 6.99% branches (150/2145), 10.64% funciones (99/930), 11.56% líneas (260/2248)**. La diferencia (49.31% vs 10.86%) confirma cuantitativamente lo que ya se sospechaba: la mayoría de `components/pages/`, `pages/`, `components/cop/` (mapa y capas, paneles de recursos/correlación/SITREP/admin de capas), y varios servicios (`sitrep`, `datacrim`, `files`, `layerData`) siguen en 0% porque ningún test los importa. Dentro de los stores: `useCopStore` quedó en 26.4% (sube de ~19-25% de la ronda anterior, pero gran parte de sus ~25 acciones async triviales de un solo `try/catch` que delegan en `c2Service` sigue sin test propio), `useRiskStore` subió a 88% y `useResourceStore` a 81.25% (ambos stores son pequeños, con pocas acciones, y ahora están cubiertos casi en su totalidad).
- `npm run lint` → mismos 26 errores/15 warnings preexistentes de la ronda anterior (`SismosCnatUnificadoPage.tsx`, `SutranPage.tsx`, `UsersPage.tsx`, `ThemeContext.tsx`, `ResourcesPage.tsx`, `RiskAnalyticsPage.tsx`, `SitrepPage.tsx`, `TasksPage.tsx`, `MilitaresPage.tsx`, `NoticiasPage.tsx`, `importToCop.ts`, `types/cop.ts`); verificado con `git status`/`git diff --stat` que ninguno de esos archivos fue modificado en esta ronda. Ninguno de los 3 archivos nuevos de este round aparece en la salida de lint.
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"** (no se cierra). Con esta ronda, `useRiskStore` y `useResourceStore` ya tienen cobertura directa alta de sus acciones async (fetch exitoso, fetch con error, al menos una escritura); `useCopStore` mejoró pero sigue bajo (26.4%) por la cantidad de acciones CRUD que aún no tienen test propio (geofences, layers, recomendaciones, ciclo de vida completo de incidentes: confirm/discard/close/update/assign). `useSitrepStore` sigue sin ningún test. El número honesto de cobertura sobre todo `src/` (10.86%, medido con `coverage.all: true`) sigue muy por debajo del 40% del criterio de éxito. Falta para cerrar: `CopMap.tsx` y las capas de mapa (`GeofenceLayer`, `HeatmapLayer`, `RouteImpactLayer`, `CriticalAssetsLayer`, `LayerRenderer`), los paneles grandes de COP (`LayerControlPanel`, `ResourcesPanel`, `LiveAlertToast`, `CriticalAssetManager`, `CorrelationPanel`, `SitrepGenerator`, `RecommendationsPanel`, `LayerAdminPanel`), los 4 servicios (`sitrep`, `datacrim`, `files`, `layerData`), `useSitrepStore`, el resto de acciones de `useCopStore`, y — opcionalmente — fijar `coverage.all: true` en `vitest.config.ts` de forma permanente para que el número reportado en CI sea siempre el honesto y no el del subconjunto tocado por tests.

---

## 13. Migración baseline real de Alembic — PW-I04 (2026-12-05)

Continuación del hallazgo documentado en la sección 10 de este mismo archivo ("no se corrigió en esa ronda, por instrucción explícita de no generar migraciones nuevas"). Esta ronda sí corrige el hallazgo: `backend/migrations/versions/71175197a3d9_initial_schema.py` ("initial_schema", primera migración de la cadena) no contenía ningún `op.create_table()`.

**Técnica usada (sin Postgres/Docker disponibles en este entorno):** se creó una base de datos SQLite vacía fuera del repo, se apuntó `alembic` a ella solo con la variable de entorno `DATABASE_URL` (mecanismo que ya soporta `backend/migrations/env.py` desde la sección 10), se hizo `alembic stamp head` (para que `--autogenerate` no rechace la operación con "Target database is not up to date") y luego `alembic revision --autogenerate -m "..."` contra esa SQLite realmente vacía. El resultado es un diff "todo es nuevo" que captura, en código Python/SQLAlchemy independiente del dialecto, el `create_table` de cada tabla de `app/models/*.py`. Este archivo de prueba se usó solo para extraer el contenido correcto y se borró — no quedó en `backend/migrations/versions/`. Ni `alembic.ini` ni `env.py` quedaron apuntando a SQLite al terminar; siguen apuntando a Postgres (overridable por `DATABASE_URL`, igual que antes).

**Hallazgo adicional durante la generación (bug real, no solo del proceso de autogenerate):** `backend/app/models/__init__.py` no importaba `User` ni `AuditLog`, y `backend/migrations/env.py` no importaba los módulos `c2_graph.py` ni `external_event.py`. En el arranque real de la app esto no causaba un bug visible porque `app/main.py` y varios `routes/*.py` importan esos submódulos de forma individual (`from app.models.user import User`, etc.), registrándolos en `Base.metadata` por otra vía — pero cualquier código que confíe en `import app.models` (como debería hacer `env.py` para que `--autogenerate` vea el esquema completo) se quedaba ciego a `users`, `audit_logs`, y las 6 tablas de `c2_graph`/`external_events`. Se corrigieron ambos archivos.

| Archivo | Tipo | Descripción | Razón | Riesgo/Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------------|------|-----------|-----------|
| `backend/app/models/__init__.py` | Modelo | Se agregan `from .user import User` y `from .audit_log import AuditLog` (faltaban) | Sin esto, `import app.models` deja `users`/`audit_logs` fuera de `Base.metadata`; rompía además la generación de la migración baseline con `NoReferencedTableError` (una FK a `users` no podía resolverse) | PW-I04, RSK-006 | Ver "Resultado de verificación" | OK | Quitar las 2 líneas agregadas |
| `backend/migrations/env.py` | Infra de migraciones | Reemplaza la lista manual de submódulos (`from app.models import user, raw_item, event, alert, audit_log, cop, sitrep, file`) por `import app.models` (el paquete) | La lista manual nunca incluía `c2_graph.py` ni `external_event.py` — 6 tablas invisibles para `--autogenerate`; además tenía 15 errores `F401` de ruff por imports sin `# noqa` | PW-I04, RSK-006 | Ver "Resultado de verificación" | OK | Revertir al import manual de submódulos |
| `backend/migrations/versions/71175197a3d9_initial_schema.py` | Migración (reescrita) | Mismo `revision`/`down_revision` (cadena intacta). Se reemplaza el contenido de `upgrade()`/`downgrade()`: ya no son solo `alter_column`/`drop_index`/`create_index`, ahora son los `create_table`/`drop_table` de las 31 tablas base (todas menos `uploaded_files`, que la crea `fd8e2c1a4b5f` justo después en la cadena). Se corrigió a mano lo que SQLite tradujo mal del tipo real de los modelos: `sa.UUID()` → `postgresql.UUID(as_uuid=True)` (todas las PK/FK UUID) y `astext_type=Text()` → `astext_type=sa.Text()` (la columna `data` JSONB de `external_events`) | Causa raíz de PW-I04: `alembic upgrade head` sobre una BD vacía fallaba con `relation "cop_layer_items" does not exist` porque la primera migración nunca creaba ninguna tabla | PW-I04, RSK-006 | Ver "Resultado de verificación" | OK (verificado con SQLite, pendiente de confirmación en CI real) | `git revert` de este archivo (vuelve a los `alter_column`/`drop_index`/`create_index` originales, que seguirían fallando contra una BD vacía) |

**Decisión tomada — por qué se reescribió `upgrade()`/`downgrade()` en el mismo archivo (opción "a" del encargo) en vez de insertar una migración nueva antes de la cadena (opción "b"):** se prefirió la opción (a) porque es la más simple de revisar (un solo archivo, mismo `revision`/`down_revision`, no hay que renumerar ni insertar nada en medio de la cadena) y porque, como ya señala el propio criterio de la tarea, nadie depende de un historial real de `alembic_version` que proteger (Alembic nunca corrió en producción — el bootstrap real siempre fue `Base.metadata.create_all()`). **No** se reincorporaron los `alter_column`/`drop_index`/`create_index` originales después del `create_table` nuevo: se verificó explícitamente (ejecutando el intento) que eso rompe, porque ese bloque era un diff incremental contra un estado de base de datos intermedio que ya no existe una vez que el `create_table` parte directamente del estado final de los modelos actuales:
- Varios `create_index` del bloque viejo (`ix_cop_layer_items_category`/`layer_id`/`parent_id`, `idx_events_location_type`/`risk_updated`/`type_risk`, y 10 `ix_events_*` más) chocan con índices que el propio `create_table` nuevo ya deja creados (mismo nombre) → `relation already exists`.
- Los `drop_index` del bloque viejo sobre `idx_layer_items_category`/`layer_id`/`parent_id` (nombres pre-rename) y el `drop_constraint` sobre `cop_operational_tasks_incident_id_fkey` apuntan a objetos que el `create_table` nuevo nunca crea (el modelo actual de `OperationalTask.incident_id` ya no tiene esa FK, y los índices de `cop_layer_items` ya nacen con el nombre `ix_*` nuevo) → `index/constraint does not exist`.

El estado final de columnas e índices que esos `alter_column`/`*_index` perseguían ya queda reflejado directamente en el `create_table`, por estar generado desde los modelos actuales — no hace falta "terminar de migrar" nada después de crear las tablas.

**`uploaded_files` excluida a propósito:** la tabla ya la crea `fd8e2c1a4b5f_add_uploaded_files_table.py`, que corre justo después en la cadena (`down_revision = '71175197a3d9'`). Incluirla también en la baseline duplicaría el `create_table` y la segunda migración fallaría con "relation already exists".

**`backend/migrations/001_add_audit_and_hash_columns.sql` (SQL suelto, fuera de la cadena de Alembic) — no se integró en esta ronda:** se revisó su contenido contra los modelos actuales y es **redundante**: las columnas que agrega (`audit_logs.correlation_id`/`outcome`, `events.content_hash`/`pipeline_trace_id`, `raw_items.content_hash`/`pipeline_trace_id`) y los índices compuestos de `cop_incidents` (`idx_incidents_status_risk`, `idx_incidents_type_status`) ya están declarados en `app/models/audit_log.py`, `event.py`, `raw_item.py` y `cop.py` respectivamente, y por tanto ya forman parte del `create_table` de esta migración baseline. Aplicar el `.sql` contra una base de datos bootstrapeada con `alembic upgrade head` sería inocuo (usa `ADD COLUMN IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`) pero crearía índices duplicados con nombre distinto al de SQLAlchemy (`idx_events_content_hash` además de `ix_events_content_hash`, mismo propósito). No se decidió formalmente en esta ronda si eliminar el `.sql`, integrarlo como una migración histórica de Alembic, o dejarlo documentado como legado — queda explícitamente pendiente en `20_PENDING_WORK.md` (PW-I04).

**Resultado de verificación:**
- Sin Docker ni Postgres disponibles en este entorno (igual que en la sección 10) — no se pudo correr contra Postgres real.
- Lo que sí se verificó de punta a punta con una SQLite nueva y vacía (no la misma usada para generar el autogenerate; una completamente nueva, para simular "BD vacía real"): `alembic upgrade head` → `alembic downgrade base` → `alembic upgrade head` (el mismo ciclo de reversibilidad que corre el job `backend-migration-test` de CI) terminó **sin errores**, incluyendo las 31 tablas de la baseline + `uploaded_files` de la segunda migración. Se necesitaron dos shims de compilación/ejecución, aplicados únicamente desde un script fuera del repo (nunca en `env.py` ni en los archivos de migración reales): (1) compilar `postgresql.JSONB` como `TEXT` bajo el dialecto sqlite (SQLite no tiene JSONB nativo) y (2) convertir en no-op el `op.execute("CREATE EXTENSION ...")` de `fd8e2c1a4b5f` bajo sqlite (SQLite no tiene `CREATE EXTENSION`). Ambas piezas son correctas y se dejaron intactas en los archivos reales de migración — son válidas y necesarias para Postgres real. **Esto no es una prueba definitiva contra Postgres**: tipos/sintaxis específicos de Postgres (más allá de los dos ya identificados) podrían comportarse distinto; la verificación definitiva queda para el job `backend-migration-test` de CI la próxima vez que esto se pushee.
- `python -c "import app.models; from app.core.database import Base; print(sorted(Base.metadata.tables.keys()))"` → confirma las 32 tablas esperadas (31 de la baseline + `uploaded_files`).
- `python -c "import app.main"` → la app sigue importando correctamente tras los cambios en `app/models/__init__.py`.
- `ruff check backend/migrations/` → el archivo de migración reescrito mantiene exactamente los mismos 5 errores de boilerplate que ya tenía antes de este cambio (`UP035` + `I001` + 3× `UP007` en las anotaciones `revision`/`down_revision`/`branch_labels`/`depends_on`, idéntico patrón al de `fd8e2c1a4b5f_add_uploaded_files_table.py`, confirmado comparando contra el archivo original vía `git show HEAD:...`) — no se introdujeron errores nuevos. `backend/migrations/env.py` mejoró de 15 errores (`F401` por los imports de submódulos sin `# noqa`) a 2 (`I001`, orden de imports preexistente en el estilo del archivo).
- `pytest -m "service or core"` (desde `backend/`, con `DATABASE_URL` apuntando a una SQLite local para que `Settings` no falle al importar) → 3 tests pasan, 2 fallan por `ModuleNotFoundError: No module named 'sentence_transformers'` en `tests/test_metrics.py` (dependencia de NLP no instalada en este entorno, archivo que no se tocó en esta ronda — no relacionado con este cambio).

**Estado de PW-I04:** pasa de "Abierto" a **"En progreso"** (no se cierra: el criterio de éxito exige que el job `backend-migration-test` de CI, hoy `continue-on-error: true`, pase a ser bloqueante, y eso requiere un run real de CI contra Postgres que no se puede disparar desde este entorno). Queda pendiente: (1) confirmar en un run real de CI, (2) decidir sobre `001_add_audit_and_hash_columns.sql` (ver arriba), (3) una vez confirmado (1), quitar el `continue-on-error: true` del job. **Mitigación de RSK-006 actualizada** en `docs/audit/17_RISK_REGISTER.md` con nota de este avance.

---

## 14. Señales base de calidad NLP vía `/metrics` — mitigación parcial de RSK-007 (2026-12-05)

Mitigación parcial de `RSK-007` (`docs/audit/17_RISK_REGISTER.md`: "degradación silenciosa del pipeline NLP sin monitoreo"). El alcance de esta ronda es **solo** exponer las señales de confianza/calidad que el código ya calcula internamente, extendiendo el `MetricsCollector`/`CollectorRegistry` existente (`backend/app/core/metrics.py`, cerrado originalmente en PW-O03) — no se implementó drift detection estadístico ni el dashboard (eso sigue siendo PW-O02, fuera de alcance, requiere Grafana).

**Señales encontradas en el código (no inventadas):**
- `backend/app/services/classifier_trainer.py::classify()` ya calcula una confianza real: `max(predict_proba)` del modelo entrenado (`LogisticRegression` vía scikit-learn, método `"trained"`) o la similitud coseno contra los prototipos de categoría cuando no hay modelo entrenado (`event_classifier.zero_shot_classify()`, método `"zero_shot"`). Ambas ya se devolvían como `confidence` en la respuesta, solo no se exponían como métrica.
- `backend/app/services/embedding_service.py::_cached_encode()` es el único punto real de generación de embeddings (sentence-transformers `all-MiniLM-L6-v2`); su salida no traía ninguna señal de calidad propia, pero la norma L2 del vector es un proxy barato y ya disponible con `numpy` (sin agregar dependencias) para detectar embeddings degenerados (p.ej. colapso a vector casi nulo tras un fallo silencioso del modelo o un cambio de versión).
- **Hallazgo importante que limita el alcance real de esta mitigación:** el pipeline de streaming en vivo (`nlp_consumer.py` → `event_consumer.py` → `event_engine.py`) **no llama** a `classifier_trainer.classify()` ni a `event_classifier.classify_event()/zero_shot_classify()` — el tipo de evento del pipeline en vivo nunca pasa por el clasificador ML/zero-shot (está pendiente como ítem 6 de `docs/FASE_5_IA_ML.md`: "Integrar el clasificador ML en el pipeline de streaming", no abordado aquí). El clasificador solo se invoca hoy vía `POST /ml/classify` y `POST /ml/zero-shot` (`backend/app/routes/ml.py`), uso manual/admin. La métrica `nlp_classifier_confidence` por tanto solo tendrá datos reales cuando se use esos endpoints, hasta que se resuelva esa integración pendiente. Los embeddings sí se generan en el pipeline en vivo (`event_engine.py::process_event`/`find_similar_event`), así que `nlp_embedding_norm` sí tiene cobertura real end-to-end hoy.
- Se verificó además, de paso, que `nlp_consumer.py` ya llama a `analyze(text, title=...)` esperando claves (`language`, `event_type`, `location`, `region`, `district`) que la firma actual de `app.services.nlp_service.analyze(text, sources=None)` / `nlp_analyze()` no provee — esto es un hallazgo preexistente de desalineación entre el consumer y el servicio NLP, no introducido en esta ronda y no corregido aquí (fuera del alcance de esta tarea puntual); se deja constancia para que se evalúe como ítem de backlog aparte.

| Archivo | Tipo | Descripción | Razón | Riesgo afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| `backend/app/core/metrics.py` | Observabilidad | Agrega `NLP_EMBEDDING_NORM` (Histogram, buckets 0.1–20) y `NLP_CLASSIFIER_CONFIDENCE` (Histogram con label `method`, buckets 0.0–1.0) al `registry` de Prometheus existente; agrega `MetricsCollector.record_embedding_norm()` y `MetricsCollector.record_classifier_confidence()` | RSK-007 no tenía ninguna señal de calidad NLP expuesta | RSK-007 | Ver "Resultado de verificación" | OK | Quitar las 2 métricas + los 2 métodos nuevos |
| `backend/app/services/embedding_service.py` | Instrumentación | `_cached_encode()` registra `metrics.record_embedding_norm(norm)` tras cada cómputo real del modelo (no en `get_embedding()`, para no contar hits de la `lru_cache` como nuevas muestras); import diferido de `app.core.metrics` envuelto en `try/except` para no romper el cómputo del embedding si el registro de la métrica fallara | Único punto real de generación de embeddings del proyecto | RSK-007 | Ver "Resultado de verificación" | OK | Quitar el bloque `try/except` agregado |
| `backend/app/services/classifier_trainer.py` | Instrumentación | `classify()` registra `metrics.record_classifier_confidence(confidence, method=...)` en ambas ramas (`"trained"` y `"zero_shot"`) antes de retornar | Único punto donde el proyecto calcula hoy una confianza real de clasificación de evento | RSK-007 | Ver "Resultado de verificación" | OK | Quitar las 2 líneas agregadas |
| `backend/tests/test_metrics.py` | Test nuevo | 5 tests: registro directo de ambas métricas en el collector (`core`), métrica de embedding alimentada con datos reales tras `get_embedding()` (`service`, `slow`), métrica de clasificador alimentada con datos reales tras `classify()` (`service`, `slow`), y que ambas aparezcan en el body de `GET /metrics` (`route`) | Confirmar que las métricas nuevas aparecen en `/metrics` con datos reales, no solo declaradas | RSK-007 | Ver "Resultado de verificación" | OK | Eliminar los 5 tests agregados |

**Resultado de verificación (2026-12-05, Windows, Python 3.13, sin venv dedicado — Python global del sistema):**
- `pytest tests/test_metrics.py -m "not slow"` → **7 passed** (incluye los 3 tests nuevos que no requieren el modelo real: 2 `core` + 1 `route`).
- `pytest -k "metrics or nlp"` → **13 passed, 3 failed**. De los 3 fallos: 2 son los tests nuevos marcados `slow` (`test_embedding_service_feeds_embedding_norm_metric_with_real_data`, `test_classifier_trainer_feeds_classifier_confidence_metric_with_real_data`) y fallan por `ModuleNotFoundError: No module named 'sentence_transformers'` — **no instalado en este entorno local** (confirmado que es una limitación preexistente del entorno, no de este cambio: el test preexistente `tests/test_classifier_trainer.py`, que no se tocó en esta ronda, falla con el mismo error exacto, y la sección 13 de este mismo archivo ya documentó este mismo gap el 2026-12-05 en una ronda anterior). El tercer fallo (`tests/test_e2e.py::test_nlp`) es un test end-to-end preexistente que requiere un servidor corriendo en `http://localhost:8000` (no disponible en este entorno) y no está relacionado con este cambio.
- `pytest -m "service or core"` → 3 passed, 2 failed (mismos 2 fallos por `sentence_transformers` ausente).
- `ruff check app/core/metrics.py app/services/embedding_service.py app/services/classifier_trainer.py tests/test_metrics.py` → `embedding_service.py` y `tests/test_metrics.py` sin errores; los pocos errores reportados en `metrics.py`/`classifier_trainer.py` son preexistentes (`BLE001`, `UP045`/`UP007`) en líneas que esta ronda no tocó — confirmado línea por línea.
- `ruff check .` (repo completo) → 1092 errores preexistentes, ninguno nuevo atribuible a esta ronda (ver confirmación anterior archivo por archivo).
- `mypy app --ignore-missing-imports --no-strict-optional` → falla igual que en rondas anteriores con `Source file found twice under different module names: "time_utils" and "app.utils.time_utils"` (problema estructural preexistente de falta de `__init__.py`/layout de paquete, ya reportado en rondas previas; no se intentó corregir aquí, fuera de alcance de esta tarea puntual).

**Estado de la mitigación de RSK-007:** sigue **"Abierto"** (severidad/probabilidad sin cambios — el riesgo de fondo, no tener dashboard ni alertas de drift, sigue igual). Se actualiza el campo "Mitigación actual" en `docs/audit/17_RISK_REGISTER.md` para reflejar que ahora existen dos señales base expuestas vía `/metrics` (norma de embeddings con cobertura real en el pipeline en vivo; confianza del clasificador solo con cobertura real vía `/ml/classify`/`/ml/zero-shot`, no en el pipeline en vivo todavía). Pendiente explícito para una ronda futura: (1) el dashboard/alertas de drift propiamente dichos (PW-O02), (2) integrar el clasificador ML al pipeline de streaming (ítem 6 de `docs/FASE_5_IA_ML.md`) para que `nlp_classifier_confidence` tenga cobertura real end-to-end, (3) revisar la desalineación encontrada entre `nlp_consumer.py` y la firma actual de `nlp_service.analyze()`.

---

## 15. Redis AOF + volumen persistente — mitigación parcial de RSK-005 (2026-12-07)

Mitigación parcial de `RSK-005` (`docs/audit/17_RISK_REGISTER.md`: "Redis se ejecuta sin configuración de persistencia; un reinicio o fallo pierde todo"). El alcance de esta ronda, autorizado explícitamente por el usuario como excepción puntual a la regla de no tocar `docker-compose.yml`, es **solo** AOF + volumen de datos — Redis Sentinel (failover multi-nodo) queda fuera de alcance y sigue cubierto por `PW-I01` (HA deployment).

| Archivo | Tipo | Descripción | Razón | Riesgo afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|-----------------|------|-----------|-----------|
| `docker-compose.yml` | Infra | Servicio `redis`: se agrega `command: redis-server --appendonly yes --appendfsync everysec` y `volumes: [redis_data:/data]`; se agrega `redis_data:` a la sección `volumes:` de nivel superior (mismo patrón que `postgres_data`/`uploads_data`) | Sin AOF ni volumen, un reinicio o recreación del contenedor perdía rate limits, cache de eventos (`RedisCache`), estado de entidades y métricas en memoria | RSK-005 | Ver "Resultado de verificación" | OK | Quitar la línea `command:`, el `volumes:` del servicio `redis` y la entrada `redis_data:` de la sección `volumes:` de nivel superior |

**Resultado de verificación:**
- `python -c "import yaml; yaml.safe_load(open('docker-compose.yml'))"` → el YAML sigue siendo válido tras el cambio; se imprimió el diccionario del servicio `redis` resultante y contiene `command`, `volumes` y el resto de claves preexistentes intactas.
- **No se pudo levantar Docker en este entorno** (confirmado en rondas anteriores que no hay Docker local disponible) — no se verificó end-to-end que `redis-server` arranque con esas flags, que el archivo `appendonly.aof` se escriba en el volumen, ni que los datos sobrevivan a un `docker compose restart redis` o `docker compose down && up` real. Queda pendiente como verificación real para la próxima vez que se despliegue con Docker disponible.
- No se tocó ningún otro servicio (`db`, `kafka`, `zookeeper`, `backend`, `frontend`) ni variables de entorno/secretos de `docker-compose.yml`, conforme a la restricción de alcance.
- **Hallazgo revisado (sin cambios de código):** se revisó `backend/app/core/rate_limiter.py` y `backend/app/core/redis_cache.py` (los dos consumidores reales de Redis en el backend) buscando código que asuma que Redis arranca vacío. No se encontró ninguno: `RedisRateLimiter` usa claves de ventana de tiempo (`rl:{key}:{now // window_seconds}`) con `EXPIRE` explícito, así que claves de ventanas pasadas restauradas desde el AOF ya tendrían su TTL (Redis persiste los TTL en el AOF/RDB) y expirarían con normalidad; no hay ningún "reset" asumido al iniciar. `RedisCache` (`osint:event:*`, `osint:risk:*` con `SETEX`/TTL, `osint:alerts:queue` y `osint:events:recent` con `LPUSH`/`LTRIM`, `osint:metrics:*` con `INCRBY` sin TTL) tampoco asume estado vacío — simplemente lee/escribe por clave. El único cambio de comportamiento observable es que `osint:metrics:*` (contadores `INCRBY` sin expiración) y las listas `alert_queue`/`recent_events` ahora **persistirán** entre reinicios en vez de reiniciar en cero; esto es el comportamiento deseado por esta mitigación, no un bug, pero se deja constancia por si algún analista esperaba ver contadores en cero tras un reinicio planificado.

**Estado de la mitigación de RSK-005:** pasa de "Abierto" a **"Mitigado parcialmente"**. Probabilidad bajada de 3 (Media) a 2 (Baja) y Prioridad recalculada de 9 a 6 (banda "Baja — Monitorear") en `docs/audit/17_RISK_REGISTER.md`, porque un reinicio normal de contenedor/host ya no implica pérdida total de datos; el riesgo residual (fallo de disco, corrupción del volumen, sin failover automático) requiere Redis Sentinel, que permanece como alcance de `PW-I01`. No existía ningún ítem `PW-*` propio para RSK-005 en `docs/audit/20_PENDING_WORK.md` (se confirmó por grep) — no se modificó ese documento.

---

## 16. Testing de Frontend — `useSitrepStore` + 4 servicios restantes + `coverage.all: true` permanente — PW-T01 (2026-12-07)

Cuarta ronda del ítem `PW-T01`. Cierra dos huecos señalados explícitamente al cierre de la sección 12: `useSitrepStore` seguía sin ningún test, los 4 servicios (`sitrep`, `datacrim`, `files`, `layerData`) seguían sin ningún test, y el número de cobertura honesto (`coverage.all: true` sobre todo `src/`) solo se había medido de forma temporal, sin quedar fijado en el repo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/vitest.config.ts` | Config | Se agrega `test.coverage: { all: true, provider: "v8", include: ["src/**/*.{ts,tsx}"], exclude: [...] }` de forma permanente (ya no es un experimento temporal revertido tras medir, como en las secciones 9 y 12) | Sin `all: true`, `npm run test:coverage` solo mide los archivos que los tests importan, inflando artificialmente el % reportado (49.31% vs el 10.86% real medido en la sección 12); el criterio de éxito de `PW-T01` exige el número real sobre todo `frontend/src/` | PW-T01 | Ver "Resultado de verificación" | OK | Quitar el bloque `coverage` agregado |
| `frontend/src/store/useSitrepStore.test.ts` | Test nuevo | 12 tests sobre `useSitrepStore`: `fetchSitreps` exitoso/con error, `getReport` exitoso/con error, `getReportText` exitoso/con error (ambos ignoran el error silenciosamente, por diseño del store), `generateSitrep` exitoso (incluye verificar que refresca la lista llamando a `fetchSitreps`)/con error, `downloadPdf` exitoso/con error, `clearSelection()`, `reset()`. Mockea `sitrepService` completo con `vi.mock`, mismo patrón que `useRiskStore.test.ts`/`useResourceStore.test.ts` | Único store de los 4 de COP/SITREP sin ningún test directo | PW-T01 | 12 pass | OK | Eliminar archivo |
| `frontend/src/services/sitrep.service.test.ts` | Test nuevo | 7 tests: `listReports()` sin parámetros (limit por defecto 20) y con `reportType`+`limit`, `getReport()`, `getReportText()`, `downloadPdf()` (verifica el nombre de archivo `sitrep_<id>.txt` pasado a `api.downloadFile`), `generate()` con solo `scope` y con todos los parámetros opcionales. Mockea `api` de `utils/api.ts`, mismo patrón que `risk.service.test.ts` | Servicio sin test | PW-T01 | 7 pass | OK | Eliminar archivo |
| `frontend/src/services/datacrim.service.test.ts` | Test nuevo | 4 tests: `getStats()`, `getHeatmap()` sin parámetros, con todos los filtros (`year`/`month`/`crime_type`/`region`) y con filtro parcial | Servicio sin test | PW-T01 | 4 pass | OK | Eliminar archivo |
| `frontend/src/services/files.service.test.ts` | Test nuevo | 9 tests: `upload()` construye el `FormData` correcto (con y sin `incidentId`/`description` opcionales), `list()` con y sin `incidentId`, `delete()`, `downloadUrl()`, `getThumbnailUrl()` en sus 3 ramas (con `thumbnail_url`, sin él pero `mime_type` de imagen, archivo no-imagen sin thumbnail) | Servicio sin test; es el único de los 4 que usa `FormData` y `File`, patrón no cubierto todavía por ningún test existente | PW-T01 | 9 pass | OK | Eliminar archivo |
| `frontend/src/services/layerData.service.test.ts` | Test nuevo | 2 tests: `fetchData()` exitoso devuelve el resultado de `api.get`, `fetchData()` con error de red devuelve `[]` sin lanzar excepción (el servicio atrapa el error internamente, a diferencia del resto de servicios que no tienen `try/catch` propio) | Servicio sin test | PW-T01 | 2 pass | OK | Eliminar archivo |

**Resultado de verificación:**
- `npm run test` → **17 archivos de test, 107 tests, todos pasando** (antes: 12 archivos, 73 tests).
- `npm run test:coverage`, ahora con `coverage.all: true` fijado de forma permanente en `vitest.config.ts` (ya no es necesario ningún truco temporal para obtener el número honesto) → **13.69% statements (364/2658), 8.62% branches (185/2145), 12.9% funciones (120/930), 14.41% líneas (324/2247)** sobre todo `frontend/src/`. Sube desde el 10.86%/6.99%/10.64%/11.56% medido en la sección 12, por la cobertura nueva de `useSitrepStore.ts` (100%, 25/25 statements) y de los 4 servicios nuevos (`files.service.ts` 100%, `sitrep.service.ts` 100%, `datacrim.service.ts` y `layerData.service.ts` no aparecieron desglosados en la tabla de consola por un glitch de renderizado del reporter al paginar la salida — confirmado con `coverage/coverage-final.json` que sí están instrumentados y cubiertos; el total agregado de la última línea del resumen ("Statements: 13.69% (364/2658)") sí los incluye). Nota: en la tabla por archivo impresa en consola, la fila de `useSitrepStore.ts` tampoco se renderizó visualmente a pesar de estar 100% cubierta (confirmado leyendo `coverage-final.json` directamente: 25/25 statements) — es un artefacto de la herramienta al mostrar la tabla, no un problema de medición; los totales agregados son correctos.
- Sigue muy lejos del 40% del criterio de éxito. Lo que queda en 0% (confirmado por archivo en el reporte): todo `CopMap.tsx` y las capas de mapa (`GeofenceLayer`, `HeatmapLayer`, `RouteImpactLayer`, `CriticalAssetsLayer`, `LayerRenderer`), casi todos los paneles grandes de `components/cop/` (`CriticalAssetManager`, `LayerAdminPanel`, `LayerControlPanel`, `LiveAlertToast`, `RecommendationsPanel`, `ResourcesPanel`, `SitrepGenerator`, `FileUpload`, `AlertCorrelationPanel`, `CopToolbar`, `IncidentDetailDrawer`, `TeamsManager`, `TimelinePanel`, `ScorePanel`, `ResizeHandle`, salvo `AuditLogPanel.tsx` que ya estaba en 70.58% de una ronda anterior), casi todas las páginas de `components/pages/` y `src/pages/` (`AuditPage`, `BomberosPage`, `ConfigPage`, `MilitaresPage/SismosCnatUnificadoPage`, `NoticiasPage`, `ProfilePage`, `SutranPage`, `UsersPage`, `ResourcesPage`, `RiskAnalyticsPage`, `SitrepPage`, `TasksPage` — solo `CopPage.tsx` 71.92% y `LoginPage.tsx` 90.9% tienen cobertura real), `useDelitoStore.ts` y `useStore.ts` (0%), `importToCop.ts` (0%), y gran parte de `c2.service.ts` (28.35%) y `api.ts` (26.86%, solo lo que los tests de servicios ejercitan indirectamente).
- `npm run lint` → mismos 26 errores/15 warnings preexistentes (confirmado comparando contra `git stash`: idéntico recuento 41 problems antes y después de este cambio). Ninguno de los 6 archivos nuevos/modificados de esta ronda aparece en la salida de lint.
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"** (no se cierra). `coverage.all: true` queda fijado de forma permanente — a partir de ahora el número de `npm run test:coverage` (en local o en CI) es siempre el real sobre todo `frontend/src/`, sin necesidad de ningún paso manual adicional. De los 4 stores principales de COP/SITREP, los 3 pequeños (`useRiskStore` 88%, `useResourceStore` 81.25%, `useSitrepStore` 100%) ya están bien cubiertos; `useCopStore` sigue bajo (26.4%, sin tocar en esta ronda) por la cantidad de acciones CRUD pendientes (geofences, layers, recomendaciones, ciclo de vida de incidentes). Los 4 servicios que faltaban ya tienen test. Para acercarse al 40% real falta, en orden de impacto esperado por tamaño de archivo: los paneles grandes de COP y las capas de mapa listadas arriba (son la mayor masa de código en 0%), el resto de páginas en `components/pages/`/`src/pages/`, y el resto de acciones de `useCopStore`.

---

## 17. OpenTelemetry tracing (FastAPI + SQLAlchemy + Redis + spans manuales en el pipeline Kafka) — mitigación parcial de PW-O01 (2026-12-07)

Mitigación parcial de `PW-O01` (`docs/audit/20_PENDING_WORK.md`: "Integrar OpenTelemetry para distributed tracing a través del pipeline Kafka (Ingesta → NLP → Event → Risk) y requests HTTP"). Alcance deliberadamente acotado para esta ronda: instrumentar el código con el SDK de OpenTelemetry sin desplegar ningún collector (Jaeger/OTLP) — eso es infraestructura/`docker-compose.yml`, fuera de alcance sin confirmación explícita del usuario.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/requirements.txt` | Dependencias | Agrega `opentelemetry-api==1.46.1`, `opentelemetry-sdk==1.46.1`, `opentelemetry-instrumentation-fastapi==0.67b1`, `opentelemetry-instrumentation-sqlalchemy==0.67b1`, `opentelemetry-instrumentation-redis==0.67b1`, `opentelemetry-exporter-otlp-proto-http==1.46.1` (versiones fijadas entre sí, verificadas resolubles con `pip install --dry-run`) | Dependencias mínimas pedidas por el alcance de PW-O01 | PW-O01 | Instalación verificada (`pip install`) | OK | Quitar las 6 líneas agregadas |
| `backend/app/core/tracing.py` | Módulo nuevo | `setup_tracing(app, engine)`: crea un `TracerProvider` con `Resource(service.name=osint-intel-backend)`; agrega `BatchSpanProcessor(OTLPSpanExporter())` solo si `OTEL_EXPORTER_OTLP_ENDPOINT` está en el entorno, `BatchSpanProcessor(ConsoleSpanExporter())` si no está definida y `settings.ENV == "development"`, o ningún `SpanProcessor` en cualquier otro caso (el `TracerProvider` queda activo pero sin exportar, para no ensuciar logs de producción con spans que nadie va a leer sin collector configurado); instrumenta FastAPI/SQLAlchemy/Redis. `get_tracer()` y `start_span()` (context manager) para instrumentación manual, con degradación a no-op si OTel falla, sin tragarse excepciones de negocio del código envuelto. Todo el módulo nunca lanza: cualquier fallo se degrada a un `logger.warning`/`logger.debug` | Núcleo de la mitigación: nada de esto requiere red ni un collector corriendo | PW-O01 | Ver "Resultado de verificación" | OK | Eliminar el archivo y las 2 líneas de `backend/app/main.py` que lo invocan |
| `backend/app/main.py` | Instrumentación | En `lifespan()`, antes de `Base.metadata.create_all(...)`: `from app.core.tracing import setup_tracing; setup_tracing(app, engine)`, envuelto en `try/except` con `logger.warning` (redundante con el try/except interno de `setup_tracing`, a propósito, para que ni siquiera un fallo de import pueda tumbar el arranque) | FastAPI debe instrumentarse antes de servir requests; el `lifespan` corre antes de que lleguen requests y antes de que se construya el middleware stack de Starlette | PW-O01 | Ver "Resultado de verificación" | OK | Quitar el bloque `try/except` agregado |
| `backend/app/services/streaming/nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py` | Instrumentación | Cada consumer envuelve el procesamiento de un item con `start_span("pipeline.<stage>_consumer.process_item", **{"pipeline.trace_id": ..., "pipeline.stage": ..., ...})`, con atributos adicionales por etapa (`raw_item.id`/`event_type` en NLP, `event.id` en Event, `risk.score`/`risk.level` en Risk) y `span.record_exception(e)` en la rama de error existente. El manejo de errores/`continue`/`finally: db.close()` original se preserva sin cambios de comportamiento | Dar al menos un span por item procesado en cada etapa del pipeline Kafka, como pide el alcance mínimo de PW-O01 | PW-O01 | Ver "Resultado de verificación" | OK | Quitar el import de `start_span` y des-indentar el bloque `with start_span(...):` en los 3 archivos |
| `backend/tests/core/test_tracing.py` | Test nuevo | 7 tests (`core`): `setup_tracing()` no lanza sin `OTEL_EXPORTER_OTLP_ENDPOINT` ni con `engine=None`; `get_tracer()` devuelve un tracer usable; `start_span()` yield-ea un span, soporta atributos `None`, propaga excepciones de negocio sin tragárselas, y se degrada a no-op silencioso si `get_tracer` falla (vía `monkeypatch`) | Confirmar que el módulo funciona hoy sin ningún collector corriendo, sin red | PW-O01 | 7 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-07, Windows, Python 3.13, entorno local sin Docker/Postgres/Kafka reales):**
- Instalación real de los 6 paquetes de OTel con `pip install` (no solo `--dry-run`), confirmando que resuelven sin conflictos contra las dependencias ya instaladas (`requests`, `protobuf`, etc.).
- Smoke test manual (fuera de pytest): `setup_tracing()` llamado dos veces en el mismo proceso con apps/engines distintos no lanza (OTel solo permite fijar el `TracerProvider` global una vez; la segunda llamada solo loggea un warning interno de la librería, confirmado leyendo el código fuente de `opentelemetry.trace.set_tracer_provider`). Con `OTEL_EXPORTER_OTLP_ENDPOINT` fijado a un endpoint inalcanzable (`http://127.0.0.1:44317`), `setup_tracing()` retorna en <1s sin excepción ni bloqueo (el `BatchSpanProcessor` exporta en background, de forma best-effort) — confirma que no hace falta ningún collector corriendo para que el código funcione.
- `pytest -k tracing` → **7 passed** (los 7 tests nuevos).
- `pytest -m "core or service"` → 10 passed, 2 failed; los 2 fallos son preexistentes (`ModuleNotFoundError: No module named 'sentence_transformers'` en `tests/test_metrics.py`, no instalado en este entorno local — mismo gap ya documentado en las secciones 13 y 14 de este archivo, no relacionado con este cambio).
- `pytest -m "not integration"` (suite completa salvo los tests que requieren Postgres real) → **179 passed, 18 failed, 3 skipped**. Los 18 fallos son todos preexistentes y no relacionados con este cambio: 10 por `sentence_transformers` ausente (`test_classifier_trainer.py`, `test_event_classifier.py`, 2 de `test_metrics.py`, 2 de `test_rag_service.py`) y 6 por `ConnectionError` en `test_e2e.py` (requiere un servidor real en `http://localhost:8000`, no disponible en este entorno — igual que lo documentado en la sección 14).
- `ruff check app/core/tracing.py tests/core/test_tracing.py` → sin errores (tras aplicar `--fix` para el orden de imports y agregar `# noqa: BLE001`/`# noqa: BLE001, S110` justificados en los 3 puntos donde el módulo atrapa `Exception` deliberadamente para no tumbar el arranque de la app ni los threads daemon del pipeline).
- `ruff check app/` completo: 998 errores preexistentes antes de este cambio (confirmado con `git stash`/`git stash pop`) → 1000 después, de los cuales los únicos 2 nuevos atribuibles a este cambio están en `backend/app/main.py`/los 3 consumers (bloques de import ya marcados `I001` como no-ordenados desde antes de este cambio, y un `except Exception` final preexistente en cada consumer que ya se reportaba igual antes de agregar los spans) — no se introdujo deuda de lint nueva relevante.
- `mypy app --ignore-missing-imports --no-strict-optional` → falla igual que en rondas anteriores con `Source file found twice under different module names: "core" and "app.core"` (problema estructural preexistente de layout de paquete, ya reportado en rondas previas — se confirmó que ocurre también sin este cambio, no se intentó corregir aquí, fuera de alcance).

**Estado de PW-O01:** pasa de "Abierto" a **"En progreso"** (no se cierra: el criterio de éxito exige "traces completas visibles desde request HTTP hasta resultado de risk engine" contra un collector real, y eso requiere desplegar Jaeger/un collector OTLP — infraestructura fuera de este alcance — y confirmar la propagación de contexto end-to-end, que hoy no existe entre los 3 consumers del pipeline, solo spans independientes correlacionados por el atributo `pipeline.trace_id`). Pendiente explícito para una ronda futura: (1) desplegar Jaeger o un collector OTLP (tocar `docker-compose.yml`, requiere confirmación del usuario) y fijar `OTEL_EXPORTER_OTLP_ENDPOINT`, (2) confirmar visualmente una traza end-to-end real contra ese collector, (3) si se quiere una traza única por item en vez de spans correlacionados por atributo, implementar propagación de contexto real (inyectar/extraer `traceparent` en el payload de Kafka) entre los 3 consumers. No se encontró ningún ítem `RSK-*` propio asociado a PW-O01 en `docs/audit/17_RISK_REGISTER.md` (confirmado por grep) — no se modificó ese documento.

---

## 18. Testing de Frontend — `useCopStore` al 100% — PW-T01 (2026-12-07, ronda 5)

Quinta ronda del ítem `PW-T01`. Cierra el hueco señalado explícitamente al cierre de la sección 16: de los 4 stores grandes de COP/SITREP, `useCopStore` era el único que seguía rezagado (26.4%), con ~25 acciones CRUD (geofences, layers, recomendaciones, ciclo de vida de incidentes) sin test propio.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/store/useCopStore.test.ts` | Test ampliado | Se agregan ~54 tests nuevos (sobre los 8 ya existentes) cubriendo prácticamente todas las acciones públicas del store: `fetchLayers`, `fetchResources`, `fetchCriticalAssets`, `updateCriticalAsset`, `deleteCriticalAsset`, `fetchGeofences`, `updateGeofence`, `deleteGeofence`, `fetchRouteImpacts`, `fetchTimeline`, `fetchRecommendations`, `dismissRecommendation`, `fetchIncidentDetail`, `createIncident`, `confirmIncident`, `discardIncident`, `closeIncident`, `updateIncident`, `deleteIncident`, `assignIncident`, `setLayer`, `addLayer`, `updateLayer`, `removeLayer`, `setFilter`, `setSelectedIncident`, `setWsConnected`, `addNotification`, `fetchAll` — éxito y error para cada una donde aplica. Mockea `c2.service` completo con `vi.mock`, mismo patrón que `useRiskStore.test.ts`/`useResourceStore.test.ts`/`useSitrepStore.test.ts` | Era el único de los 4 stores de COP/SITREP sin cobertura real de sus acciones CRUD | PW-T01 | 62 pass (archivo) | OK | Revertir el archivo a su versión de 8 tests |

**Resultado de verificación (2026-12-07):**
- `npm run test` → **17 archivos de test, 161 tests, todos pasando** (antes: 17 archivos, 107 tests).
- `npm run test:coverage` → `useCopStore.ts` pasa de 26.4% a **100% statements, 87.5% branch, 100% funciones, 100% líneas** (las únicas ramas sin cubrir, líneas 156-177 y 300, son combinaciones de guard dentro de manejo de errores ya cubierto parcialmente). Cobertura global de `frontend/src/`: statements 13.69%→**17.15%**, branches 8.62%→**8.95%**, funciones 12.9%→**16.88%**, líneas 14.41%→**17.8%**.
- `npm run lint` → mismos 26 errores/15 warnings preexistentes (confirmado: ninguno en el archivo modificado).
- `npx tsc -b` → 0 errores.
- **Hallazgo menor no corregido (fuera de alcance):** `deleteIncident` está implementado en `useCopStore.ts` pero no declarado en la interfaz `CopState` — el test lo ejercita vía cast (`as unknown as {...}`) para no tocar código de producción no relacionado con esta tarea. Pendiente para una ronda futura: agregar `deleteIncident` a la interfaz `CopState`.

**Estado de PW-T01:** se mantiene **"En progreso"** (no se cierra: sigue muy por debajo del 40% del criterio de éxito). Con esta ronda, los 4 stores principales de COP/SITREP quedan todos bien cubiertos (`useCopStore` 100%, `useRiskStore` 88%, `useResourceStore` 81.25%, `useSitrepStore` 100%) y los 4 servicios que faltaban ya tienen test. La masa de código más grande sin cubrir sigue siendo la misma que se detalló en la sección 16: `CopMap.tsx` y las capas de mapa, los paneles grandes de `components/cop/`, casi todas las páginas de `components/pages/`/`src/pages/`, `useDelitoStore.ts`/`useStore.ts` (0%), `importToCop.ts` (0%), y gran parte de `c2.service.ts`/`api.ts`.

---

## 19. Decisión sobre `001_add_audit_and_hash_columns.sql` — cierre de la última brecha de PW-I04 (2026-12-07, ronda 5)

Resuelve la última decisión pendiente de `PW-I04` (ver nota de avance en `docs/audit/20_PENDING_WORK.md`, sección 5): qué hacer con `backend/migrations/001_add_audit_and_hash_columns.sql`, un script SQL manual fuera de la cadena de Alembic, ya verificado como redundante contra la migración baseline corregida (`71175197a3d9_initial_schema.py`).

Verificación previa a la decisión (grep en todo el repo: `backend/`, `Dockerfile`, `docker-compose.yml`, `run.sh`, `.github/`): la única referencia activa es `backend/migrations/README.md:6`, que lo documenta como comando **manual** para un humano (`docker exec -i osint_db psql ... < backend/migrations/001_add_audit_and_hash_columns.sql`). No aparece en ningún script o workflow que lo ejecute automáticamente — está efectivamente muerto en el flujo real de despliegue.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/migrations/001_add_audit_and_hash_columns.sql` | Doc/comentario | Se agrega un comentario de cabecera (14 líneas, sin tocar el SQL funcional) marcándolo como legado/superseded: explica que no se ejecuta automáticamente en ningún flujo real, que todo su contenido ya está cubierto por el `create_table` de `71175197a3d9_initial_schema.py`, y que se conserva solo como referencia histórica (es un no-op inocuo si se ejecutara, por el `IF NOT EXISTS`) | Decisión explícita pendiente desde la corrección de PW-I04: no borrar un script de BD sin certeza absoluta, pero dejar constancia clara de que ya no es necesario ejecutarlo | PW-I04 | `ruff check migrations/` sin cambios; `pytest -m "service or core"` 10 pass / 2 fail (preexistentes) | OK | Quitar las 14 líneas de comentario agregadas |

**Estado de PW-I04:** se mantiene **"En progreso"**. Con esta ronda queda resuelta la última decisión de alcance abierta (el archivo SQL legado). Lo único que falta para cerrar el ítem por completo es la confirmación real del job `backend-migration-test` de CI contra Postgres real la próxima vez que esto se pushee (ese job sigue en `continue-on-error: true` hasta tener ese resultado).

---

## 20. Propagación real de contexto OTel entre los consumers Kafka — cierra el gap de contexto de PW-O01 (2026-12-07, ronda 5)

Cierra el gap explícito señalado al final de la sección 17: "no hay propagación de contexto distribuido real entre los 3 consumers... cada span es independiente, correlacionado solo por el atributo `pipeline.trace_id`, no por un trace de OTel compartido". El cliente Kafka real del proyecto es `kafka-python` (`backend/app/core/kafka_producer.py`/`kafka_consumer.py`), que soporta headers nativos de mensaje — se usó ese mecanismo estándar (headers W3C `traceparent`/`tracestate` vía `opentelemetry.propagate`), no un campo extra en el payload JSON de negocio.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/app/core/tracing.py` | Ampliación | `start_span()` acepta ahora `parent_context` (keyword-only, opcional) para abrir el span como hijo de un contexto extraído en vez del contexto activo implícito. Nuevas funciones `inject_trace_context_as_kafka_headers()` y `extract_trace_context_from_kafka_headers(headers)`, ambas never-throw (degradan a `None`) | Dar al módulo las primitivas de propagación sin romper la API existente usada en las 3 rondas anteriores | PW-O01 | Ver tests nuevos | OK | Revertir a la firma anterior de `start_span()` y quitar las 2 funciones |
| `backend/app/core/kafka_producer.py` | Ampliación | `produce(topic_key, message, headers=None)` — nuevo parámetro opcional, retrocompatible (las 2 llamadas existentes fuera del pipeline, en `routes/raw_items.py` y `services/ingestion_service.py`, no lo usan y sigue funcionando igual) | Permitir pasar headers de Kafka sin romper los llamadores existentes | PW-O01 | — | OK | Quitar el parámetro `headers` |
| `backend/app/services/streaming/nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py` | Instrumentación | Cada consumer extrae `parent_context` de los headers del mensaje entrante al abrir su `start_span()`, e inyecta el contexto de su propio span como headers del mensaje que produce hacia el siguiente topic (en `risk_consumer.py` también hacia `alerts`). El atributo propio `pipeline.trace_id` se mantiene sin cambios, ahora coexistiendo con un trace de OTel real y continuo | Cerrar el gap de propagación de contexto entre las 3 etapas del pipeline | PW-O01 | Ver tests nuevos | OK | Quitar las llamadas a `inject_trace_context_as_kafka_headers`/`extract_trace_context_from_kafka_headers` en los 3 archivos |
| `backend/tests/core/test_tracing.py` | Test ampliado | 3 tests nuevos (sobre los 7 existentes): inyección/extracción sin span activo o sin headers devuelven `None`; `test_kafka_header_propagation_links_consumer_span_as_child_of_producer_span` usa un `InMemorySpanExporter` del SDK de OTel para simular un ciclo producer→consumer y confirmar que el span del consumer comparte `trace_id` con el del producer y tiene su `span_id` como `parent` | Confirmar la propagación real sin necesitar Kafka/collector corriendo | PW-O01 | 10 pass (7 preexistentes + 3 nuevos) | OK | Eliminar los 3 tests nuevos |

**Resultado de verificación (2026-12-07):**
- `pytest tests/core/test_tracing.py -v` → **10 passed**.
- `pytest -m "service or core"` → 13 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente, confirmado idéntico con `git stash`).
- `ruff check app/core/tracing.py app/core/kafka_producer.py app/services/streaming/` → 16 errores, **idénticos antes y después** (confirmado con `git stash`/`git stash pop`) — ninguno nuevo.
- `mypy app/core/tracing.py --ignore-missing-imports --no-strict-optional --explicit-package-bases` (el comando exacto de CI sigue fallando por el problema estructural preexistente de layout de paquete, ya documentado en rondas anteriores) → 3 errores, todos preexistentes en `app/core/config.py`, ninguno en `tracing.py`.

**Estado de PW-O01:** se mantiene **"En progreso"**. Con esta ronda el trace de OTel ya es continuo y real desde `nlp_consumer` → `event_consumer` → `risk_consumer` (mismo `trace_id`, parent/child correctos), verificable en cualquier backend compatible una vez haya un collector desplegado. Gaps que quedan, fuera de alcance: (1) el primer productor del pipeline (`raw-items`, en `services/ingestion_service.py`/`routes/raw_items.py`) todavía no inyecta headers de tracing, así que el primer span real nace en `nlp_consumer` (root span), no conectado al trace de la request HTTP que originó la ingesta — pendiente para una ronda futura; (2) sigue sin haber un collector real desplegado (Jaeger/Tempo), eso requiere tocar `docker-compose.yml` con confirmación explícita del usuario.

---

## 21. Testing de Frontend — `useDelitoStore`/`useStore`/`importToCop` al 90-100% — PW-T01 (2026-12-14, ronda 6)

Sexta ronda del ítem `PW-T01`. Cierra los 3 últimos archivos en 0% de cobertura fuera de los componentes/páginas grandes de COP (ya documentados como pendientes en la sección 18): `useDelitoStore.ts`, `useStore.ts` e `importToCop.ts`.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/store/useDelitoStore.test.ts` | Test nuevo | 29 tests: las 6 acciones `fetch*` (éxito/no-ok/error de red) y las 5 acciones `set*` en cascada (`setYear`/`setCrimeType`/`setDepartment`/`setProvince`/`setDistrict`), verificando limpieza de campos dependientes, refetch correctos y construcción de `URLSearchParams`. Este store llama `fetch` crudo + `authHeaders()` directamente, no un `*.service.ts` — se mockeó `fetch` global en vez de un servicio | Store sin cobertura | PW-T01 | 29 pass | OK | Eliminar archivo |
| `frontend/src/store/useStore.test.ts` | Test nuevo | 31 tests: las 8 acciones `fetch*` (incluye `fetchEvents` con construcción completa de query params — `TYPE_MAP`/`RISK_MAP`, regiones, distritos, rango de tiempo, búsqueda), `fetchAlerts`, `fetchAll`, y las acciones síncronas (`toggleFilterRegion`/`toggleFilterDistrict`/`setFilterType`/`setFilterRisk`/`setTimeRange`/`setSearchQuery`/`incrementNotifications`). Mockea `utils/api` completo y `useAuthStore` (`token: null`) para que `connectWebSocket()` interno corte temprano sin abrir un WebSocket real | Store sin cobertura, el más grande de los 3 (293 líneas) | PW-T01 | 31 pass | OK | Eliminar archivo |
| `frontend/src/services/importToCop.test.ts` | Test nuevo | 3 tests: defaults aplicados con campos mínimos, campos opcionales pasados tal cual, y manejo del `catch` que devuelve `false` sin propagar la excepción cuando `createIncident` rechaza. Mockea el store hermano `useCopStore` | Servicio sin cobertura | PW-T01 | 3 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test` → **20 archivos de test, 224 tests, todos pasando** (antes: 17 archivos, 161 tests).
- `npm run test:coverage` → `useDelitoStore.ts` 100% statements/100% funcs/87.10% branch; `useStore.ts` 90.15% statements/87.10% funcs/70.83% branch (lo no cubierto es `connectWebSocket()` interno: parseo de mensajes WS y reconexión, deliberadamente no ejercitado para no abrir un WebSocket real en el test); `importToCop.ts` 100%/100%/100%. Cobertura global de `frontend/src/`: statements 17.15%→**25.05%**, branches 8.95%→**14.26%**, funciones 16.88%→**21.39%**, líneas 17.8%→**25.81%**.
- `npm run lint` → mismos 26 errores/15 warnings preexistentes (ninguno en los 3 archivos nuevos; el único error en código de producción tocado — `importToCop.ts:22` `any` — ya existía antes, no se modificó esa línea).
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"** (25.05% real, sigue debajo del 40% del criterio de éxito). Con esta ronda ya no queda ningún store o servicio de los existentes en 0% de cobertura — la masa pendiente para llegar al 40% es exclusivamente de componentes/páginas grandes (`CopMap.tsx` y capas de mapa, paneles grandes de `components/cop/`, casi todas las páginas de `components/pages/`/`src/pages/`), ya detallada en la sección 16.

---

## 22. Bootstrap de Playwright E2E — PW-T02 (2026-12-14, ronda 6)

Bootstrap inicial del ítem `PW-T02` (Tests E2E), cuya dependencia (`PW-T01` con framework instalado) está satisfecha desde hace varias rondas. Alcance deliberadamente acotado a esta ronda: instalar, configurar mínimamente, y un flujo de prueba de concepto real (login) con la red mockeada — no la suite completa de flujos críticos (dashboard/eventos/alertas/SITREP) que describe el ítem, eso queda para rondas futuras.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/package.json`, `package-lock.json` | Dependencia | `@playwright/test` como devDependency; scripts `test:e2e`/`test:e2e:ui` | Framework E2E pedido por PW-T02 | PW-T02 | — | OK | `npm uninstall @playwright/test` + quitar scripts |
| `frontend/playwright.config.ts` | Config nueva | `testDir: "./e2e"`, proyecto único Chromium, `webServer` que corre `npm run build && npm run preview -- --port 4173 --strictPort` (bundle propio por corrida, no depende de un `dist/` dejado por otro job), `baseURL: http://localhost:4173` | Config mínima para correr E2E contra un build real del frontend, sin backend real | PW-T02 | — | OK | Eliminar archivo |
| `frontend/e2e/login.spec.ts` | Test nuevo | 2 tests: login exitoso (mock `POST **/api/auth/login` + `GET **/api/auth/check`, confirma navegación fuera de `/login`) y login fallido (mock de error, confirma mensaje de error y permanencia en `/login`). Hallazgo documentado en el spec: la app no tiene una ruta `/login` real en React Router (`ProtectedRoute.tsx` renderiza `LoginPage` directamente mientras la sesión no sea válida); el "sale de /login" se confirma por el montaje de `<Routes>` y su catch-all redirigiendo a `/mapadelito` tras login exitoso — no es un bug introducido, es cómo ya funciona la app | Flujo crítico más simple como prueba de concepto de la configuración E2E | PW-T02 | 2 pass | OK | Eliminar archivo |
| `frontend/.gitignore` | Config | Agrega `playwright-report/`, `test-results/`, `e2e/.auth/`, `blob-report/` | Artefactos de Playwright no deben trackearse | PW-T02 | — | OK | Quitar las 4 líneas |
| `.github/workflows/ci.yml` | CI | Nuevo job `frontend-e2e` (`continue-on-error: true`, mismo patrón que `pip-audit`/`npm audit`/`backend-migration-test`): instala Chromium, corre `npm run test:e2e`, sube `playwright-report/` como artifact con `if: always()` | Integrar el E2E a CI sin bloquear el pipeline hasta que la suite crezca y se estabilice | PW-T02 | — | OK | Quitar el job `frontend-e2e` |
| `frontend/vitest.config.ts` | Fix de regresión | Se agrega `test.exclude: ["**/node_modules/**", "**/dist/**", "e2e/**"]` | **Corrección aplicada por el orquestador, no por el subagente**: sin esto, Vitest también intentaba recolectar `e2e/login.spec.ts` con su propio runner (coincide con el glob por defecto de Vitest para `*.spec.ts`) y fallaba con `Error: Playwright Test did not expect test.describe() to be called here` — detectado en la verificación consolidada de esta ronda, no por el subagente de PW-T02 | PW-T02 | Ver "Resultado de verificación" | OK | Quitar la línea `exclude` agregada |

**Resultado de verificación (2026-12-14):**
- `npm run test:e2e` → **2 passed (5.7s)**.
- `npm run test` (Vitest) → tras el fix de `vitest.config.ts`: **20 archivos, 224 tests, todos pasando** (antes del fix, Vitest reportaba "1 failed | 20 passed" por intentar correr `e2e/login.spec.ts` con su propio runner).
- `npm run lint` → mismos 26 errores/15 warnings preexistentes.
- `npx tsc -b` → 0 errores (`e2e/` y `playwright.config.ts` quedan fuera del build de TS del proyecto principal sin exclusión explícita, porque `tsconfig.app.json` ya solo incluye `src`).

**Estado de PW-T02:** pasa de "Abierto" a **"En progreso"**. Falta, para avanzar más: cobertura de los flujos críticos reales (dashboard/COP, eventos, alertas, SITREP, recursos/tareas), persistencia de sesión autenticada entre tests (`storageState`) para no repetir el mock de login en cada spec, considerar un job adicional contra un backend real (staging) para detectar drift de contrato de API, y evaluar pasar el job de CI a bloqueante una vez que la suite crezca y se estabilice.

---

## 23. Instrumentación del primer productor del pipeline — cierra el último gap de contexto de PW-O01 (2026-12-14, ronda 6)

Cierra el gap explícito señalado al final de la sección 20: "el primer productor del pipeline (`raw-items`) todavía no inyecta headers de tracing, así que el trace real no arranca desde la request HTTP que originó la ingesta".

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/app/routes/raw_items.py` | Instrumentación | En `ingest_stream()`, antes de cada `produce("raw_items", item)` se llama `inject_trace_context_as_kafka_headers()` (reusa el span activo de la request HTTP, auto-instrumentado por `FastAPIInstrumentor` vía `setup_tracing()`, sin abrir un span manual nuevo) y se pasan los headers a `produce(..., headers=...)` | El endpoint HTTP es la entrada real de ese flujo de ingesta; el span de FastAPI ya existe, solo faltaba propagarlo a Kafka | PW-O01 | Ver tests | OK | Quitar la llamada a `inject_trace_context_as_kafka_headers` y el parámetro `headers` |
| `backend/app/services/ingestion_service.py` | Instrumentación | En `ingest_real_to_kafka()`, cada iteración del loop `for item in filtered:` se envuelve con `start_span("pipeline.ingestion.process_item", **{"pipeline.trace_id": ..., "pipeline.stage": "ingestion", ...})` (mismo patrón que los 3 consumers), inyectando los headers del span recién abierto en `produce(..., headers=...)`. Como `start_span()` sin `parent_context` usa el contexto activo, cuando esta función corre dentro del endpoint HTTP `POST /raw-items/ingest-real` el span queda como hijo real de esa request; cuando corre desde el scheduler (sin request HTTP), queda como su propio root span | Esta función la invoca tanto el scheduler como un endpoint HTTP — necesitaba su propio span real en ambos casos | PW-O01 | Ver tests | OK | Quitar el `with start_span(...)` y la inyección de headers |
| `backend/tests/core/test_tracing.py` | Test nuevo | `test_inject_trace_context_captures_active_span_as_headers`: abre un span real con `start_span()`, llama `inject_trace_context_as_kafka_headers()` dentro de ese `with`, y confirma que el header `traceparent` devuelto contiene el `trace_id`/`span_id` exactos del span capturado por un `InMemorySpanExporter` | Confirmar que la inyección captura de verdad el span activo de una request, sin necesitar Kafka/collector corriendo | PW-O01 | 1 pass (11 total en el archivo) | OK | Eliminar el test |

**Resultado de verificación (2026-12-14):**
- `pytest tests/core/test_tracing.py -v` → **11 passed** (10 preexistentes + 1 nuevo).
- `pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).
- `ruff check app/routes/raw_items.py app/services/ingestion_service.py app/core/tracing.py` → 18 errores, **idénticos antes y después** (confirmado con `git stash`/`git stash pop`) — ninguno nuevo.

**Estado de PW-O01:** se mantiene **"En progreso"** (no se cierra: sigue sin desplegarse un collector real). Pero a nivel de código, la propagación de contexto distribuido queda ahora completa de extremo a extremo: request HTTP (`POST /raw-items/ingest-stream` o `/ingest-real`) → productor `raw_items` (headers inyectados) → `nlp_consumer` → productor `nlp_results` → `event_consumer` → productor del siguiente topic → `risk_consumer`. Un `trace_id` de OTel real puede seguirse desde la request HTTP original hasta el resultado del risk engine, con `pipeline_trace_id` como atributo humano-legible en paralelo. Lo único que falta para el criterio de éxito completo es desplegar un collector OTLP/Jaeger real para visualizarlo — eso sigue requiriendo tocar `docker-compose.yml` con confirmación explícita del usuario.

---

## 24. Testing de Frontend — `AuditPage`/`UsersPage`/`SitrepPage` al 91-97% — PW-T01 (2026-12-14, ronda 7)

Séptima ronda del ítem `PW-T01`. Ya no quedaba ningún store ni servicio sin cobertura (ver sección 21); el gap restante son componentes/páginas. Esta ronda cubre 3 páginas pequeñas/medianas sin ningún test previo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/pages/AuditPage.test.tsx` | Test nuevo | 6 tests: bloqueo de acceso para no-admin, estado de carga, render de registros, filtro de acción (dispara refetch con `action=` en query string), paginación (botón "anterior" deshabilitado en página 1, avance de página con nuevo `skip`) | Página sin cobertura; usa `fetch` directo a `/api/audit`, no `utils/api.ts` | PW-T01 | 6 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/UsersPage.test.tsx` | Test nuevo | 8 tests: bloqueo de acceso para no-admin, estado de carga, render de usuarios (email, estado activo/inactivo, "Nunca" para `last_login_at` null), regla de negocio (no se muestra botón activar/desactivar sobre el propio usuario logueado), abrir/cerrar formulario, crear usuario (`POST` + refetch + cierre de formulario), toggle activar/desactivar (`PATCH` + refetch) | Página sin cobertura | PW-T01 | 8 pass | OK | Eliminar archivo |
| `frontend/src/pages/SitrepPage.test.tsx` | Test nuevo | 11 tests: `fetchSitreps()` al montar, estado vacío, spinner de carga, error del store, render de lista, generar SITREP con `scope` + refetch, seleccionar reporte (`getReport`+`getReportText`), botón PDF de un ítem sin disparar selección (`stopPropagation`), detalle del reporte seleccionado, copiar texto al portapapeles (`navigator.clipboard.writeText`), descargar PDF desde el panel de detalle | Página sin cobertura; usa `useSitrepStore`, sin `import()` dinámico de otros stores | PW-T01 | 11 pass | OK | Eliminar archivo |

**Hallazgo real detectado (no corregido, fuera de alcance — candidato a ítem de backlog futuro):** `riskBadge()` en `frontend/src/pages/SitrepPage.tsx` (línea 43) hace `if (!level) return STATUS_BADGE.informativo`, pero `STATUS_BADGE` (`frontend/src/types/status.ts`, línea 130) **no tiene una clave `informativo`** — esa clave solo existe como el valor de `Severity.INFORMATIONAL` en un mapa distinto (línea 87), no como key de `STATUS_BADGE`. Un reporte con `risk_level` null/undefined hace que `riskBadge(...)` devuelva `undefined`, y el acceso a `.colors` en el JSX (líneas 113 y 170) lanzaría un `TypeError` en producción. No se corrigió en esta ronda (no era necesario para poder testear, y las reglas del proyecto piden no refactorizar producción sin necesidad); el test de esta ronda no ejercita deliberadamente ese caso. Recomendado para una ronda futura.

**Resultado de verificación (2026-12-14):**
- `npm run test` → **23 archivos de test, 247 tests, todos pasando** (antes: 20 archivos, 224 tests). Confirmado estable con 3 corridas consecutivas tras la ronda (ver sección 26 sobre el falso positivo detectado por el subagente de PW-T02).
- `npm run test:coverage` → `AuditPage.tsx` 96.77% statements/67.85% branch/85.71% funcs; `UsersPage.tsx` 97.43%/76.66%/92.3%; `SitrepPage.tsx` 91.66%/90.69%/85.71%. Cobertura global de `frontend/src/`: statements 25.05%→**29.42%**, branches 14.26%→**18.04%**, funciones 21.39%→**24.62%**, líneas 25.81%→**30.66%**.
- `npm run lint` → mismos 26 errores/15 warnings preexistentes (ninguno en los archivos nuevos).
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"** (29.42% real, sigue debajo del 40%). Queda pendiente: `CopMap.tsx` y capas de mapa, paneles grandes de `components/cop/`, el resto de páginas más grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`, `ResourcesPage`, `TasksPage`, `ConfigPage`, `ProfilePage`).

---

## 25. Flujo E2E de dashboard/COP tras login — PW-T02 (2026-12-14, ronda 7)

Continúa el ítem `PW-T02`. El flujo de auth (login) ya estaba cubierto (sección 22); esta ronda agrega el flujo "dashboard/COP" del alcance mínimo ("auth → dashboard → eventos → alertas").

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/e2e/dashboard.spec.ts` | Test nuevo | 2 tests: tras login exitoso, navegación al módulo COP real (`/cop`, vía el botón de sidebar "COP - Puesto de Comando" — la ruta por defecto post-login es `/mapadelito`, no COP) y confirmación de que `CopPage` renderiza KPIs e incidentes reales (mock de `GET /api/c2/kpis` e `/api/c2/incidents`, catch-all `**/api/**` → `[]` para el resto de llamadas de `fetchAll()`); segundo test con datos vacíos (incidentes/KPIs en cero) confirma que la página no se rompe y muestra el estado vacío de `CorrelationPanel` ("No hay grupos de correlación") | Hallazgo de arquitectura documentado en el spec: la ruta post-login por defecto es `/mapadelito` (`DelitoUnificadoPage`), no el módulo COP — se navega explícitamente a `/cop` | PW-T02 | 2 pass (4 total con `login.spec.ts`) | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test:e2e` → **4 passed** (2 de `login.spec.ts` + 2 nuevos de `dashboard.spec.ts`).
- `npm run test` (Vitest) → sin afectación del cambio E2E (ver sección 24 para el resultado real, estable en 247 tests).
- `npm run lint`/`npx tsc -b` → sin regresiones.

**Estado de PW-T02:** se mantiene **"En progreso"**. Falta el flujo de eventos/alertas (`.../eventos`, `.../alertas`) para completar el alcance mínimo del ítem.

---

## 26. Falso positivo de "test roto" durante ejecución concurrente de subagentes — nota operativa, sin ítem de backlog asociado

Durante esta ronda, el subagente de PW-T02 reportó un fallo real en `frontend/src/pages/SitrepPage.test.tsx` (`TypeError: [AsyncFunction writeText] is not a spy or a call to a spy!`) al correr `npm run test`. La verificación consolidada del orquestador confirmó que el archivo **no tiene ningún problema**: 3 corridas consecutivas de la suite completa (247 tests) y una corrida aislada del archivo pasan limpio. Causa raíz: los 3 subagentes de esta ronda trabajan en paralelo sobre el mismo working tree; el subagente de PW-T02 corrió `npm run test` en una ventana en la que el subagente de PW-T01 todavía estaba escribiendo/guardando `SitrepPage.test.tsx` (ambos archivos no tienen relación de dependencia entre sí, pero comparten el mismo directorio de trabajo en disco). No requiere ninguna corrección de código — se deja documentado aquí para que una futura ronda no vuelva a investigarlo como si fuera un bug nuevo.

---

## 27. Bootstrap de CD — build+publish de imágenes Docker a GHCR — PW-I03 (2026-12-14, ronda 7)

Bootstrap inicial del ítem `PW-I03` (CD Pipeline), cuya dependencia (`PW-T01` con tests en CI) está satisfecha desde hace varias rondas. El ítem completo pide un pipeline de CD de punta a punta (deploy automático a staging, approval manual para producción, rollback automático) — eso requiere un entorno de staging/producción real que no existe todavía. El alcance de esta ronda es solo el primer eslabón real y verificable: construir y publicar las imágenes Docker del backend y del frontend a GitHub Container Registry (GHCR) en cada push a `main`, sin ningún paso de deploy real.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `.github/workflows/ci.yml` | CI | Nuevo job `cd-publish-images`: corre solo en push a `main` (`if: github.ref == 'refs/heads/main' && github.event_name == 'push'`), depende de `backend-test`/`frontend-lint`, hace login a GHCR con `docker/login-action` usando `secrets.GITHUB_TOKEN` (ningún secreto nuevo), y publica con `docker/build-push-action` 2 imágenes (`ghcr.io/<repo>-backend` y `ghcr.io/<repo>-frontend`, normalizado a minúsculas) con tags `:latest` y `:sha-<7 chars>`, usando `backend/Dockerfile`/`frontend/Dockerfile` ya existentes (reusa el mismo patrón de build que el job `docker-build` ya existente, solo agrega login+push). `continue-on-error: true` porque es la primera vez que corre en CI real (sin Docker disponible en este entorno de desarrollo para verificarlo localmente) — mismo patrón que `pip-audit`/`npm audit`/`backend-migration-test`/`frontend-e2e` | Primer eslabón verificable de PW-I03 sin necesitar un entorno de staging/producción que todavía no existe | PW-I03 | Ver "Resultado de verificación" | OK | Quitar el job `cd-publish-images` |

**Resultado de verificación (2026-12-14, sin Docker disponible en este entorno local):**
- Sintaxis YAML del workflow validada con `python -c "import yaml; yaml.safe_load(...)"` — parsea correctamente, lista los 8 jobs esperados incluyendo `cd-publish-images`.
- **No se pudo verificar un build/push Docker real** (sin Docker CLI/daemon en este entorno) — revisión manual línea por línea de `backend/Dockerfile`/`frontend/Dockerfile` sin errores obvios de sintaxis; son los mismos Dockerfile que ya usa el job `docker-build` existente, así que si ese job pasa hoy en CI, el build en sí funciona. Lo único no verificado end-to-end es específicamente el login+push a GHCR, que requiere la primera corrida real en GitHub Actions tras el push a `main`.
- `cd frontend && npm run test` → 247 passed (sin afectación, solo se tocó YAML).
- `cd backend && pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).

**Estado de PW-I03:** pasa de "Abierto" a **"En progreso"** — sub-paso "build+publish de imágenes a GHCR" resuelto a nivel de código, pendiente de confirmación real en CI. Falta, en orden lógico: (1) un entorno de staging real al que desplegar (hoy no existe, es la dependencia bloqueante), (2) deploy automático a staging consumiendo las imágenes `:sha-<short>` publicadas, (3) gate de approval manual para producción (GitHub Environments con "required reviewers", nativo de Actions), (4) deploy a producción con verificación post-deploy, (5) rollback automático si el health check post-deploy falla.

---

## 28. Fix de bug real + cobertura de `ResourcesPage`/`TasksPage`/`ConfigPage` — PW-T01 (2026-12-14, ronda 8)

Octava ronda del ítem `PW-T01`. Cierra el hallazgo real documentado al final de la sección 24 (`riskBadge()` devolviendo `undefined` para `risk_level` null/undefined) y cubre 3 páginas más sin test.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/types/status.ts` | Fix de bug | Se agrega la entrada `informativo: { label: "Informativo", colors: "bg-gray-500/20 text-gray-400" }` a `STATUS_BADGE` (mismo estilo que `cerrado`, ya existente). Fix mínimo: NO se tocó `riskBadge()` en `SitrepPage.tsx`, solo se agregó la clave que faltaba | Un reporte con `risk_level` null/undefined hacía que `riskBadge(...)` devolviera `undefined` y el acceso a `.colors` en el JSX lanzara `TypeError` en producción (hallazgo de la ronda 7, sección 24) | PW-T01 | Ver test de regresión | OK | Quitar la línea agregada a `STATUS_BADGE` |
| `frontend/src/pages/SitrepPage.test.tsx` | Test de regresión | Nuevo test que renderiza un reporte con `risk_level: null` y confirma que no lanza excepción y muestra el badge "Informativo" (antes del fix fallaba con `TypeError: Cannot read properties of undefined (reading 'colors')`) | Confirmar el fix y prevenir regresión futura | PW-T01 | 1 pass (12 total en el archivo) | OK | Eliminar el test |
| `frontend/src/pages/ResourcesPage.test.tsx` | Test nuevo | 11 tests: fetch/estado vacío/loading/error, render con badges, los 3 filtros (status/unitType/search), abrir/cerrar formulario, creación, y el flujo de "Asignar a Incidente" (abrir selector, cancelar) | Página sin cobertura | PW-T01 | 11 pass | OK | Eliminar archivo |
| `frontend/src/pages/TasksPage.test.tsx` | Test nuevo | 13 tests: fetch/render/estado vacío/error, filtros de estado/prioridad, completar/cancelar tarea, tareas completadas sin botones de acción, apertura de formulario con carga de recursos y generación de ID (`T{n}-ddmmyy`), advertencia sin recursos disponibles, creación exitosa y error de creación | Página sin cobertura | PW-T01 | 13 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/ConfigPage.test.tsx` | Test nuevo | 8 tests: render inicial (tab "General"), toggle de modo oscuro (requiere `ThemeProvider`, con `matchMedia` stubeado), navegación a las 4 pestañas restantes, y confirmación de que lanza si se renderiza fuera de `ThemeProvider` | Página sin cobertura | PW-T01 | 8 pass | OK | Eliminar archivo |

**Hallazgo real detectado (no corregido, fuera de alcance — candidato a ítem futuro):** en `ResourcesPage.tsx`, el `<select>` de "Seleccionar incidente" del flujo de asignación tiene `onChange` llamando `setShowAssign(e.target.value)`, que sobrescribe el id del recurso (usado para controlar qué panel de asignación está abierto) con el id del incidente seleccionado — la condición `showAssign === r.id` deja de cumplirse y el panel se cierra solo antes de poder hacer click en "Asignar", por lo que `assignResource` nunca se invoca en la práctica desde la UI real.

**Resultado de verificación (2026-12-14):**
- `npm run test` → **26 archivos de test, 280 tests, todos pasando** (antes: 23 archivos, 247 tests). Confirmado estable en la verificación consolidada del orquestador.
- `npm run test:coverage` → `ResourcesPage.tsx` 64.44% statements/83.67% branch; `TasksPage.tsx` 88.73%/87.76%; `ConfigPage.tsx` 100%/100%; `SitrepPage.tsx` sube a 94.44%/95.35%; `types/status.ts` 100%. Cobertura global de `frontend/src/`: statements 29.42%→**33.78%**, branches 18.04%→**23.07%**, funciones 24.62%→**29.13%**, líneas 30.66%→**35.42%**.
- `npm run lint` → mismos 26 errores/15 warnings preexistentes.
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"** (33.78% real, sigue debajo del 40%). Queda pendiente: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`, `ProfilePage`).

---

## 29. Flujo E2E de "eventos" (`/mapadelito`) — PW-T02 (2026-12-14, ronda 8)

Continúa el ítem `PW-T02`. Auth (login) y dashboard/COP ya estaban cubiertos (secciones 22 y 25); esta ronda agrega el flujo de "eventos" del alcance mínimo ("auth → dashboard → eventos → alertas"): la ruta de aterrizaje por defecto tras login es `/mapadelito` (`DelitoUnificadoPage`), la visualización principal de eventos/delitos de la plataforma.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/e2e/events.spec.ts` | Test nuevo | 2 tests: tras login, la app aterriza en `/mapadelito` sin navegación manual y renderiza el heading "Mapa del Delito", el contador de denuncias, el panel de tipos de delito y un punto del mapa (mock de `GET /api/datacrim/crime-types`/`years`/`departments`/`update-info`/`heatmap`/`provinces`); segundo test con todas las respuestas vacías confirma que la página no se rompe y muestra "0 denuncias"/"0 incidentes · 0 puntos mostrados" | Cubrir el flujo de "eventos" del alcance mínimo de PW-T02 | PW-T02 | 2 pass (6 total con `login.spec.ts`+`dashboard.spec.ts`) | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test:e2e` → **6 passed** (2 de login + 2 de dashboard + 2 nuevos de events).
- `npm run test` (Vitest) → sin afectación (ver sección 28 para el resultado real).
- `npm run lint`/`npx tsc -b` → sin regresiones.

**Estado de PW-T02:** se mantiene **"En progreso"**. Falta el flujo de "alertas" para completar el alcance mínimo del ítem.

---

## 30. Primeros ADRs de decisiones reales — PW-D01 (2026-12-14, ronda 8)

Primer avance del ítem `PW-D01` (Architecture Decision Records), con alcance deliberadamente acotado: documentar en formato ADR (MADR simplificado) las decisiones de arquitectura que este proyecto tomó y aplicó realmente durante las 7 rondas de mejora anteriores, con evidencia verificable en `19_CHANGES_APPLIED.md`/`20_PENDING_WORK.md`/`17_RISK_REGISTER.md` — no el conjunto completo de 10-15 ADRs sobre decisiones arquitectónicas originales (FastAPI, Kafka, pgvector, spaCy) que el ítem describe, porque esas no tienen hoy evidencia documental de una evaluación real de alternativas.

| Archivo | Tipo | Descripción | Ítem afectado |
|---------|------|-------------|----------------|
| `docs/adr/README.md` | Nuevo | Índice: qué es un ADR en este proyecto, tabla de los 5 ADRs con su ítem `PW-*`/`RSK-*` relacionado, y sección "Pendiente" explícita sobre el resto del alcance original de PW-D01 | PW-D01 |
| `docs/adr/0001-testing-framework-frontend.md` | Nuevo | Vitest+RTL (unit/componentes) y Playwright (E2E), basado en las secciones 7, 9, 12, 16, 18, 21, 22, 24, 25, 26 de `19_CHANGES_APPLIED.md` | PW-T01, PW-T02 |
| `docs/adr/0002-observabilidad-opentelemetry-prometheus.md` | Nuevo | Prometheus + OpenTelemetry sin collector real desplegado, basado en las secciones 8, 17, 20, 23 | PW-O01, PW-O03 |
| `docs/adr/0003-estrategia-migraciones-alembic.md` | Nuevo | Reescribir la migración baseline de Alembic (PW-I04) en vez de abandonar Alembic o `create_all()`, basado en las secciones 10, 13, 19 | PW-I04, RSK-006 |
| `docs/adr/0004-cd-bootstrap-ghcr-sin-deploy-real.md` | Nuevo | CD acotado a build+publish a GHCR sin deploy real (PW-I03), basado en la sección 27 | PW-I03 |
| `docs/adr/0005-redis-persistencia-aof.md` | Nuevo | Redis AOF `everysec` en vez de RDB o ambos (RSK-005), basado en la sección 15 y la entrada RSK-005 del registro de riesgos | RSK-005 |

Cada ADR distingue explícitamente las alternativas realmente evaluadas y descartadas según la documentación existente (p. ej. los `alter_column`/`drop_index` originales de la migración baseline, probados y descartados según la sección 13) de las inferencias razonables del redactor sobre alternativas no documentadas (p. ej. Jest vs. Vitest, Cypress vs. Playwright, RDB vs. AOF vs. `always`/`everysec`), marcadas como tales en cada documento.

---

## 31. Fix del bug de asignación en `ResourcesPage` + cobertura de `ProfilePage` — PW-T01 (2026-12-14, ronda 9)

Novena ronda del ítem `PW-T01`. Cierra el hallazgo real documentado al final de la sección 28 (el `<select>` de asignación de `ResourcesPage.tsx` cerraba el panel solo, impidiendo asignar un recurso desde la UI real) y cubre `ProfilePage.tsx`, la última página pequeña/mediana sin test.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/pages/ResourcesPage.tsx` | Fix de bug | Se introduce un estado separado `selectedIncidentId` (antes el `<select>` de "Seleccionar incidente" sobrescribía `showAssign`, el mismo estado que controla qué panel de asignación está abierto, comparándolo contra `r.id`). `handleAssign` ahora usa `selectedIncidentId` para llamar a `assignResource`, y se limpia al abrir/cancelar/asignar con éxito | El bug hacía que el panel de asignación se cerrara solo al elegir un incidente, antes de poder confirmar — `assignResource` nunca se invocaba desde la UI real | PW-T01 | Ver tests ampliados | OK | Revertir al estado único `showAssign` (reintroduce el bug) |
| `frontend/src/pages/ResourcesPage.test.tsx` | Test ampliado | 2 tests nuevos sobre los 2 ya existentes: flujo completo de asignación exitosa (selecciona incidente, click en "Asignar", confirma `assignResource` llamado con `(recurso, incidente)` y panel cerrado) y caso borde (click en "Asignar" sin incidente seleccionado no llama a `assignResource`) | Confirmar el fix y cubrir el caso borde | PW-T01 | 4 pass (archivo completo) | OK | Eliminar los 2 tests nuevos |
| `frontend/src/components/pages/ProfilePage.test.tsx` | Test nuevo | 7 tests: render de datos del usuario actual, guardar perfil (`PUT /api/auth/me` + actualización de `useAuthStore` + mensaje de éxito), error del backend al guardar, validación cliente de contraseñas no coincidentes, cambio de contraseña exitoso (`PUT /api/auth/me/password` + limpieza de campos), error del backend al cambiar contraseña, toggle de visibilidad de contraseña | Página sin cobertura (usa `fetch` directo + `useAuthStore`, sin `ThemeProvider`) | PW-T01 | 7 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test` → **27 archivos de test, 289 tests, todos pasando** (antes: 26 archivos, 280 tests).
- `npm run test:coverage` → `ResourcesPage.tsx` sube a 81.63% statements/89.79% branch (antes 64.44%/83.67%); `ProfilePage.tsx` 91.37% statements/78.26% branch. Cobertura global de `frontend/src/`: statements 33.78%→**36.13%**, branches 23.07%→**24.89%**, funciones 29.13%→**30.32%**, líneas 35.42%→**38.08%**.
- `npm run lint`/`npx tsc -b` → sin regresiones (26/15, 0 errores).

**Estado de PW-T01:** se mantiene **"En progreso"** (36.13% real, sigue debajo del 40%, pero cada vez más cerca). Ya no queda ningún hallazgo de bug conocido sin corregir en las páginas cubiertas. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`, `RiskAnalyticsPage`).

---

## 32. Flujo E2E de "alertas" en vivo (WebSocket) — completa el alcance mínimo de PW-T02 (2026-12-14, ronda 9)

Completa el ítem `PW-T02`: auth, dashboard/COP y eventos ya estaban cubiertos (secciones 22, 25, 29); esta ronda agrega el último tramo del alcance mínimo ("auth → dashboard → eventos → **alertas**"). Las alertas de este proyecto no son una página ni un endpoint de polling: son un toast en tiempo real (`LiveAlertToast.tsx`, montado en `CopPage`) que reacciona a mensajes de un WebSocket (`useWebSocketStore`).

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/e2e/alerts.spec.ts` | Test nuevo | 2 tests usando `page.routeWebSocket()` (Playwright 1.66) para interceptar la conexión real que abre `useWebSocketStore` al montar `CopPage` y enviar desde el servidor simulado un mensaje `{"type": "critical_alert.created", "data": {"title", "message", "severity"}}` (formato confirmado leyendo `useWebSocketStore.ts` y `LiveAlertToast.tsx`, no asumido): confirma que aparece un toast con el título/mensaje esperado, y que el botón "Descartar alerta" lo quita de pantalla | Cerrar el último flujo del alcance mínimo de PW-T02 | PW-T02 | 2 pass (8 total con los 3 specs anteriores) | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test:e2e` → **8 passed** (2 login + 2 dashboard + 2 eventos + 2 alertas).
- `npm run test` (Vitest) → sin afectación (ver sección 31 para el resultado real).
- `npm run lint`/`npx tsc -b` → sin regresiones.

**Estado de PW-T02:** con esta ronda, el alcance mínimo del ítem ("auth → dashboard → eventos → alertas") queda **completo**: los 4 flujos están cubiertos con 8 tests E2E pasando de verdad. Queda abierto para rondas futuras: `storageState` para no repetir el mock de login en cada spec, cobertura de más flujos (SITREP, recursos, tareas), y evaluar pasar el job de CI a bloqueante.

---

## 33. Migración `python-jose` → `PyJWT` — cierra RSK-010 a nivel de dependencias (2026-12-14, ronda 9)

Cierra el cabo suelto de RSK-010 (`docs/audit/17_RISK_REGISTER.md`) sobre `python-jose` (sin fix upstream para CVE-2024-33663/PYSEC-2024-232, proyecto prácticamente sin mantenimiento) y su dependencia transitiva `ecdsa` 0.19.2 (vulnerable a Minerva timing attack, sin fix). Antes de delegar la tarea se verificó (búsqueda web + lectura de código) que `backend/app/core/auth.py` ya mitigaba el vector específico del CVE (allowlist explícito `algorithms=[settings.JWT_ALGORITHM]`, con `JWT_ALGORITHM="HS256"` simétrico, no el escenario ECDSA/asimétrico del CVE) — el riesgo práctico de este proyecto para ese CVE puntual ya era bajo, pero `python-jose` seguía siendo una dependencia sin mantenimiento que arrastraba innecesariamente a `ecdsa`.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/requirements.txt` | Dependencia | `python-jose[cryptography]>=3.3.0` → `PyJWT>=2.8.0` | `PyJWT` es la librería JWT para Python activamente mantenida, usa `cryptography` directamente sin depender de `ecdsa` | RSK-010 | Instalación real verificada (`pip show`) | OK | Revertir la línea del requirements |
| `backend/app/core/auth.py` | Migración | `from jose import JWTError, jwt` → `import jwt`; `except JWTError` → `except jwt.PyJWTError`. API de `encode`/`decode` idéntica para HS256, sin cambio de comportamiento | Mismo patrón en los 4 archivos que usaban `jose` | RSK-010 | Ver "Resultado de verificación" | OK | Revertir el import y el except |
| `backend/app/core/ws_auth.py` | Migración | Se quita `from jose import JWTError` (el `except (JWTError, Exception)` ya era equivalente a `except Exception`, sin cambio de comportamiento) | Mismo patrón | RSK-010 | Ver "Resultado de verificación" | OK | Revertir el import |
| `backend/app/main.py` | Limpieza | Se quita `from jose import JWTError`, un import ya sin uso antes de este cambio | Import muerto detectado de paso | RSK-010 | — | OK | Revertir el import |
| `backend/app/routes/auth.py` | Migración | `from jose import JWTError, jwt` → `import jwt`; `except JWTError` → `except jwt.PyJWTError` | Mismo patrón | RSK-010 | Ver "Resultado de verificación" | OK | Revertir el import y el except |

**Resultado de verificación (2026-12-14):**
- `pip show python-jose` → ya no existe; `pip list | grep -iE "jose|ecdsa|pyjwt"` → solo `PyJWT 2.15.1`. Confirmado que nada más en el entorno depende de `ecdsa`/`rsa` tras la desinstalación (`pip check`); `pyasn1` se reinstaló por ser requerido por herramientas de pentesting ajenas a este proyecto en el mismo entorno Python compartido (no un venv dedicado — señalado explícitamente por el agente).
- `pytest -k "auth or jwt or token"` → 20 passed, 3 failed — los 3 fallos son preexistentes e infra (1 `ConnectionError` contra un servidor HTTP real no levantado en `test_e2e.py`, 2 `sqlite3.OperationalError: no such table: users` en `test_integration.py` por el fixture `client` de `conftest.py` que no dispara el `lifespan` de FastAPI) — confirmado que ocurren antes de llegar a cualquier código JWT, no relacionados con esta migración.
- `pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).
- `ruff check` sobre los 4 archivos con `--select=ALL --isolated` comparando antes/después → 160 hallazgos antes, 160 después (mismo total); por regla, `F401` bajó de 3 a 2 (una mejora: un import sin uso menos, por quitar `JWTError`/`jwt` de `jose` ya no usados) — sin regresión.
- Nuevo warning benigno (no un fallo): `InsecureKeyLengthWarning` de PyJWT en `tests/test_auth.py` porque el secreto de prueba de `conftest.py` (`"test_secret_not_for_production"`, 30 bytes) es más corto que el mínimo recomendado de 32 bytes para HS256 — es un secreto de test explícitamente marcado como no-productivo, `python-jose` simplemente no emitía esta advertencia; no requiere acción.

**Estado de RSK-010:** la mención específica de `python-jose`/`ecdsa` en el campo "Mitigación propuesta" queda **resuelta a nivel de código** — ninguno de los dos paquetes sigue en `requirements.txt` ni en el entorno. Cabo suelto explícito que sigue abierto (mismo campo de RSK-010): las dependencias **npm del frontend** sin triar siguen sin revisar, fuera del alcance de esta tarea (solo backend/Python).

---

## 34. Testing de Frontend — `RiskAnalyticsPage`/`BomberosPage` — PW-T01 (2026-12-14, ronda 10)

Décima ronda del ítem `PW-T01`. Cubre las 2 primeras páginas grandes de fuentes OSINT, sin ningún test previo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/pages/RiskAnalyticsPage.test.tsx` | Test nuevo | 18 tests: mount (`fetchHotzones`/`fetchCampaigns`), spinner/error del store, las 3 pestañas (Zonas Calientes/Campañas/Evaluar Riesgo), render de hotzones con fallbacks (coordenadas, severidad desconocida, provincia/distrito), slider de riesgo mínimo, flujo completo de "Ejecutar Correlación" (éxito/error HTTP/error de red/estado disabled), render de campañas, flujo de "Consolidar", pestaña de evaluación de riesgo completa | Página sin cobertura | PW-T01 | 18 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/BomberosPage.test.tsx` | Test nuevo | 14 tests: carga inicial, render con contadores, casos vacíos/error/fetch rechazado, los 3 filtros, refetch por rango de fechas y por botón "Actualizar", selección de incidente desde lista y desde marcador del mapa, resumen por tipo, flujo de "Importar a COP". Mockea el módulo completo `react-leaflet` (stubs simples) porque jsdom no soporta las medidas de DOM que Leaflet necesita; no mockea el paquete `leaflet` en sí | Página sin cobertura; único componente del proyecto que usa `react-leaflet` directamente (no una envoltura) | PW-T01 | 14 pass (32 con `RiskAnalyticsPage`) | OK | Eliminar archivo |

**Hallazgos reales detectados (no corregidos, candidatos a ítem futuro):**
- En `BomberosPage.tsx`, el `.map()` que renderiza los `<Marker>` usa `inc.lat!`/`inc.lng!` (non-null assertion) sin filtrar por coordenadas no nulas, a diferencia de `FitBounds` que sí filtra — un incidente sin `lat`/`lng` genera un `<Marker position={[null, null]}>`, que en Leaflet real puede lanzar un error o ubicar el pin en una posición inválida.
- En `RiskAnalyticsPage.tsx`, el selector de región (`region`/`setRegion`) es un control controlado que nunca se usa para filtrar hotzones ni se pasa a `fetchHotzones`/`handleRunCorrelation` — puramente cosmético hoy (posible placeholder intencional, no necesariamente un bug).

**Nota de testing:** `BomberosPage` calcula `filtered` en un `useEffect` separado del que fija `incidents`, lo que generaba una condición de carrera real en los tests (esperar solo a que aparezca el conteo de `incidents` no garantizaba que `filtered` ya hubiera corrido) — resuelto esperando explícitamente un elemento derivado de `filtered` antes de las aserciones siguientes; verificado estable en 4+ corridas consecutivas.

**Resultado de verificación (2026-12-14):**
- `npm run test` → **29 archivos de test, 321 tests, todos pasando** (antes: 27 archivos, 289 tests). Confirmado estable (corrida completa + corrida aislada de `BomberosPage.test.tsx`).
- `npm run test:coverage` → `BomberosPage.tsx` 100% statements/94.82% branch; `RiskAnalyticsPage.tsx` 98% statements/94.82% branch. Cobertura global de `frontend/src/`: statements 36.13%→**41.05%** (ya supera el 40% del criterio de éxito en esta métrica puntual), branches 24.89%→**30.02%**, funciones 30.32%→**35.48%**, líneas 38.08%→**43.46%**.
- `npm run lint`/`npx tsc -b` → sin regresiones (26/15, 0 errores).

**Estado de PW-T01:** se mantiene **"En progreso"** (el criterio de éxito pide 40% en todas las métricas, hoy solo statements lo supera). Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y el resto de páginas grandes (`DelitoUnificadoPage`, `SutranPage`, `NoticiasPage`, `MilitaresPage`, `SismosCnatUnificadoPage`).

---

## 35. Integración del clasificador ML al pipeline de streaming — cierra el ítem 6 de `FASE_5_IA_ML.md` (RSK-007) (2026-12-14, ronda 10)

Cierra la recomendación post-fase #6 de `docs/FASE_5_IA_ML.md` ("Integrar el clasificador ML en el pipeline de streaming"), mencionada explícitamente en la "Mitigación propuesta" de RSK-007. Hasta esta ronda, `classifier_trainer.classify()` solo tenía cobertura real vía los endpoints `POST /ml/classify`/`POST /ml/zero-shot`; el pipeline de streaming en vivo nunca lo invocaba.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/app/services/streaming/nlp_consumer.py` | Instrumentación | Dentro del mismo `with start_span(...)`, se llama a `classify(text)` en su propio `try/except Exception` (patrón defensivo igual al resto del consumer). Se agregan 3 campos puramente aditivos al payload `enriched`: `ml_category`, `ml_confidence`, `ml_method` (en `None` si la clasificación falla, para un schema predecible). `event_type` (usado por la lógica de negocio real) no se toca. Se agrega `span.set_attribute("nlp.ml_category", ...)` | Dar cobertura real end-to-end a `nlp_classifier_confidence` desde el flujo de ingesta real, no solo desde los endpoints `/ml/*` | RSK-007 | Ver tests nuevos | OK | Quitar la llamada a `classify()` y los 3 campos agregados |
| `backend/app/services/streaming/event_consumer.py` | Instrumentación | Se agregan atributos de tracing informativos (`nlp.ml_category`/`nlp.ml_confidence`) al span existente, leyendo los campos ya presentes en `nlp_data` (ninguna lógica de negocio tocada: `risk_level`/categoría final sin cambios) | Observabilidad adicional de bajo riesgo; `nlp_data` completo ya viaja hacia `event_results`, disponible para quien quiera usarlo en el futuro para una decisión real | RSK-007 | — | OK | Quitar los 2 `set_attribute` agregados |
| `backend/tests/streaming/test_nlp_consumer.py`, `backend/tests/streaming/__init__.py` | Test nuevo | 3 tests: `classify()` llamado con el texto correcto; sus 3 campos se propagan al payload producido a `nlp_results`; una excepción de `classify()` no rompe el consumer y deja los 3 campos en `None`. `get_consumer`/`analyze`/`classify` mockeados, sin Kafka/spaCy/sentence-transformers reales | Confirmar el contrato de la integración sin depender de modelos reales no instalados en este entorno | RSK-007 | 3 pass | OK | Eliminar los 2 archivos |

**Resultado de verificación (2026-12-14):**
- `pytest tests/streaming/test_nlp_consumer.py -v` → **3 passed**.
- `pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).
- `ruff check app/services/streaming/nlp_consumer.py app/services/streaming/event_consumer.py` → +1 hallazgo (`BLE001` por el nuevo `except Exception as ml_e:`), exactamente el mismo patrón defensivo ya usado en los otros 5 bloques preexistentes de ambos archivos — no es una regresión de estándar nuevo.
- `python -c "import app.services.streaming.nlp_consumer; import app.services.streaming.event_consumer"` → import limpio, sin requerir `sentence_transformers` en tiempo de import (solo al invocar `classify()`, ya protegido por `try/except`).

**Cabos sueltos honestos (no resueltos, documentados):**
1. **Performance no medida**: `classify()` agrega un embedding adicional por item procesado en el consumer (thread dedicado, no en una ruta async de FastAPI — no aplica el hallazgo S-02 de bloqueo del event loop, pero sí latencia adicional no perfilada).
2. **Uso puramente informativo**: `ml_category`/`ml_confidence` no se usan todavía para ninguna decisión real del motor de riesgo — integrarlos a esa lógica sería un cambio de negocio real, explícitamente fuera de este alcance.
3. Los 9 tests preexistentes de `test_classifier_trainer.py`/`test_event_classifier.py` que requieren `sentence_transformers` real siguen sin poder correr en este entorno local (gap de entorno ya conocido, no de esta integración).

**Estado de RSK-007:** se actualiza la "Mitigación actual" para reflejar que el ítem 6 de `FASE_5_IA_ML.md` ya está resuelto: `nlp_classifier_confidence` ahora tiene cobertura real desde el pipeline de streaming en vivo, no solo desde los endpoints manuales.

---

## 36. Documentación OpenAPI — primer lote de 6 routers — PW-D03 (2026-12-14, ronda 10)

Primer avance del ítem `PW-D03` (API Documentation). Alcance acotado a 6 routers (22 endpoints) de los 29 totales, priorizando los más sensibles/centrales: `auth.py` (7), `raw_items.py` (5), `health.py` (3), `metrics.py` (1), `users.py` (5), `audit.py` (1). Solo se agregó metadata de documentación (`summary`, `description`, `responses`, `Query(..., description=...)`) — ninguna lógica de negocio, validación, `status_code` real, nombre de parámetro o ruta fue modificada.

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/routes/auth.py` | Documentación | 7/7 endpoints con `summary`/`description` (quién puede llamarlo, rate limits, eventos de auditoría) y `responses` con los códigos reales (400/401/403/429 verificados contra los `HTTPException` del endpoint y las dependencias de `auth.py`/`rate_limiter.py`) | PW-D03 | OK |
| `backend/app/routes/raw_items.py` | Documentación | 5/5 endpoints, documentando el rate limit propio de cada uno y el comportamiento real cuando Kafka/caché no están disponibles (devuelve `None`/`[]`, no un error) | PW-D03 | OK |
| `backend/app/routes/health.py` | Documentación | 3/3 endpoints, documentando que no requieren autenticación y siempre responden 200 (el estado va en el body) | PW-D03 | OK |
| `backend/app/routes/metrics.py` | Documentación | 1/1 endpoint; ya tenía un docstring, se agregó `summary` explícito y se promovió el docstring a `description` | PW-D03 | OK |
| `backend/app/routes/users.py` | Documentación | 5/5 endpoints, todos admin-only, con `responses` 401/403/404/400 y `Query(..., description=...)` en `skip`/`limit` | PW-D03 | OK |
| `backend/app/routes/audit.py` | Documentación | 1/1 endpoint, admin-only, con `Query(..., description=...)` en sus 4 parámetros | PW-D03 | OK |

**Resultado de verificación (2026-12-14):**
- `ast.parse` sobre los 6 archivos → sin errores de sintaxis en ninguno.
- Generación real del schema OpenAPI (`app.openapi()`, con env vars dummy de `DATABASE_URL`/`KAFKA_BOOTSTRAP_SERVERS`/`REDIS_URL` para poder importar `app.main`, sin Postgres/Redis/Kafka reales corriendo) → schema válido generado sin error, confirmando que FastAPI acepta toda la metadata nueva.
- `ruff check` sobre los 6 archivos → 31 hallazgos, todos preexistentes (B008/I001/BLE001); comparado contra baseline (33) — **bajó en 2**, porque envolver `action`/`username` de `audit.py` en `Query(None, description=...)` resolvió 2 warnings `RUF013` (implicit Optional) preexistentes como efecto colateral, no por un cambio de lógica.

**Estado de PW-D03:** pasa de "Abierto" a **"En progreso"** — 22 de los endpoints totales ya documentados (6 de 29 routers). Quedan 23 routers pendientes para rondas futuras.

## 37. Documentación OpenAPI — segundo lote de 6 routers (módulo COP/SITREP) — PW-D03 (2026-12-14, ronda 11)

Segundo avance del ítem `PW-D03` (API Documentation), siguiendo el mismo patrón de la sección 36. Alcance: los 6 routers más centrales del módulo COP/SITREP (el módulo flagship del proyecto), 59 endpoints en total: `events.py` (3), `alerts.py` (3), `kpis.py` (1), `dashboard.py` (1), `cop.py` (33), `sitrep.py` (18). Solo se agregó metadata de documentación (`summary`, `description`, `responses`, `Query(..., description=...)`) — ninguna lógica de negocio, validación, `status_code` real, nombre de parámetro o ruta fue modificada.

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/routes/events.py` | Documentación | 3/3 endpoints, documentando filtros combinables de `list_events` y la dependencia de auth a nivel de router | PW-D03 | OK |
| `backend/app/routes/alerts.py` | Documentación | 3/3 endpoints, incluyendo nota sobre comportamiento real cuando el id no existe (devuelve `None`/no-op en vez de 404, no se inventó un 404 que no existe en el código) | PW-D03 | OK |
| `backend/app/routes/kpis.py` | Documentación | 1/1 endpoint, documentando el cacheo de 60s (`@cached(ttl=60)`) | PW-D03 | OK |
| `backend/app/routes/dashboard.py` | Documentación | 1/1 endpoint, documentando la consulta paralela por hilos a las 6 fuentes OSINT y que los errores por fuente se capturan internamente (siempre responde 200) | PW-D03 | OK |
| `backend/app/routes/cop.py` | Documentación | 33/33 endpoints (incidentes, capas operacionales, recursos, recomendaciones, activos críticos, geocercas, timeline, route-impacts, snapshot), con `responses` 401/404/409 verificados contra los `HTTPException` reales de cada función | PW-D03 | OK |
| `backend/app/routes/sitrep.py` | Documentación | 18/18 endpoints; se documentó que la mayoría del router no exige autenticación (solo `POST /sitrep/generate` la requiere) y que `/reports/{id}/pdf` devuelve texto plano, no un PDF binario, pese al nombre | PW-D03 | OK |

**Resultado de verificación (2026-12-14):**
- `ast.parse` sobre los 6 archivos → sin errores de sintaxis en ninguno.
- Generación real del schema OpenAPI (`app.openapi()`, con las mismas env vars dummy usadas en `backend/tests/conftest.py` para `DATABASE_URL`/`KAFKA_BOOTSTRAP_SERVERS`/`REDIS_URL`/`JWT_SECRET`/etc., sin Postgres/Redis/Kafka reales corriendo) → schema válido generado sin error (~205 KB serializado), confirmando que FastAPI acepta toda la metadata nueva.
- `ruff check` sobre los 6 archivos → 107 hallazgos, idéntico al baseline (`git show HEAD:...` de cada archivo antes del cambio) de 107 — **sin regresiones**. Durante la verificación se detectó que envolver un parámetro (`incident_id` de `GET /c2/timeline`) en `Query(None, description=...)` introducía un `B008` nuevo (función `Query` en un default que antes era `None` literal); se revirtió ese caso puntual a `Optional[uuid.UUID] = None` (la descripción del parámetro quedó igual de clara en el `description` del endpoint) para mantener el conteo de `ruff` sin cambios.

**Estado de PW-D03:** se mantiene **"En progreso"** — ya van 81 endpoints documentados (22 + 59) en 12 de los 29 routers totales. Quedan 17 routers pendientes para rondas futuras.

---

## 38. Fix de marcadores nulos en `BomberosPage` + cobertura de `DelitoUnificadoPage` — PW-T01 (2026-12-14, ronda 11)

Undécima ronda del ítem `PW-T01`. Cierra el hallazgo real documentado al final de la sección 34 (marcadores de Leaflet con coordenadas nulas en `BomberosPage.tsx`) y cubre `DelitoUnificadoPage.tsx`, la ruta de aterrizaje por defecto tras login.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/pages/BomberosPage.tsx` | Fix de bug | El `.map()` que renderiza `<Marker>` ahora filtra `filtered.filter((inc) => inc.lat && inc.lng)` antes de mapear, mismo patrón ya usado por `FitBounds` en el mismo archivo. El `!` en `position={[inc.lat!, inc.lng!]}` se mantiene (TS no hace narrowing a través de `.filter()`) pero ahora es seguro en runtime | Un incidente sin `lat`/`lng` generaba `<Marker position={[null, null]}>`, que en Leaflet real puede lanzar error o ubicar el pin en una posición inválida | PW-T01 | Ver test actualizado | OK | Quitar el `.filter()` agregado (reintroduce el bug) |
| `frontend/src/components/pages/BomberosPage.test.tsx` | Test actualizado | El test que antes documentaba el bug (`expect(getByTestId("marker-null-null")).toBeInTheDocument()`) ahora confirma lo contrario: el incidente sin coordenadas no genera marcador (`queryByTestId(...)` → `not.toBeInTheDocument()`) pero sigue apareciendo en la lista lateral "Incidentes recientes" (que no depende de `lat`/`lng`) | Confirmar el fix sin perder cobertura del caso borde | PW-T01 | 14 pass (archivo) | OK | Revertir la aserción |
| `frontend/src/components/pages/DelitoUnificadoPage.test.tsx` | Test nuevo | 18 tests: carga inicial (6 fetches en paralelo), total de denuncias/puntos, estado de carga, bloque ArcGIS/SIDPOL, selectores de año/tipo/departamento/provincia/distrito (incluyendo habilitación condicional), click en tipo de delito, botón "Actualizar", toggle de vista iconos/calor, auto-refresh cada 60s (`vi.useFakeTimers`). Mockea los módulos `DelitoMap`/`CrimeHeatmap` completos (usan `react-leaflet`/`leaflet.heat`, no soportados por jsdom) | Página sin cobertura, ruta de aterrizaje por defecto tras login (`/mapadelito`) | PW-T01 | 18 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-14):**
- `npm run test` → **30 archivos de test, 337 tests, todos pasando** (antes: 29 archivos, 321 tests).
- `npm run test:coverage` → `BomberosPage.tsx` 100% statements/95% branch; `DelitoUnificadoPage.tsx` 100% statements/84.09% branch. Cobertura global de `frontend/src/`: statements 41.05%→**42.73%**, branches 30.02%→**31.81%**, funciones 35.48%→**37.91%**, líneas 43.46%→**45.4%**.
- `npm run lint`/`npx tsc -b` → sin regresiones (26/15, 0 errores).
- `npm run test:e2e` → **8 passed** — el fix de la Parte A no rompió el flujo de eventos (`/mapadelito`) ya cubierto por `events.spec.ts`.

**Estado de PW-T01:** se mantiene **"En progreso"** (42.73% statements, 31.81% branches — statements y lines ya superan el 40%, branches y funcs siguen debajo). Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y `SutranPage`/`NoticiasPage`/`MilitaresPage`/`SismosCnatUnificadoPage`.

---

## 39. ADRs de la migración PyJWT y la integración del clasificador ML — PW-D01 (2026-12-14, ronda 11)

Segundo lote del ítem `PW-D01`, documentando 2 decisiones reales más tomadas en las rondas 9 y 10.

| Archivo | Tipo | Descripción | Ítem afectado |
|---------|------|-------------|----------------|
| `docs/adr/0006-migracion-python-jose-a-pyjwt.md` | Nuevo | Migración `python-jose` → `PyJWT` para RSK-010, basado en la sección 33. Documenta la alternativa real descartada (documentar el riesgo como aceptado sin migrar, dado que el vector práctico del CVE ya estaba mitigado) frente a la decisión de migrar igual por la dependencia sin mantenimiento | RSK-010 |
| `docs/adr/0007-integracion-clasificador-ml-pipeline-streaming.md` | Nuevo | Integración de `classify()` en `nlp_consumer.py` para RSK-007/recomendación #6 de `FASE_5_IA_ML.md`, basado en la sección 35. Documenta la decisión de alcance: campo informativo aditivo, sin tocar el motor de riesgo | RSK-007 |
| `docs/adr/README.md` | Actualizado | Se agregan las filas 0006 y 0007 al índice | PW-D01 |

**Estado de PW-D01:** se mantiene **"En progreso"** — 7 ADRs en total. Sigue pendiente el resto del alcance original del ítem (decisiones arquitectónicas originales del proyecto: FastAPI, Kafka, pgvector, spaCy — sin evidencia documental de una evaluación real de alternativas).

---

## 40. Testing de Frontend — `SutranPage`/`NoticiasPage` — PW-T01 (2026-12-15, ronda 12)

Duodécima ronda del ítem `PW-T01`. Cubre 2 páginas grandes más de fuentes OSINT, sin ningún test previo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/pages/SutranPage.test.tsx` | Test nuevo | 13 tests: carga, render combinando alertas normal/restringido/interrumpido, casos vacío/error HTTP/error de red, filtros de búsqueda y motivo, refetch por rango de fechas y botón "Actualizar", selección desde lista y desde marcador, resumen por motivo, flujo "Importar a COP" (`POST /api/c2/incidents`). Mockea `react-leaflet` completo (mismo patrón que `BomberosPage.test.tsx`) | Página sin cobertura; usa `react-leaflet` directamente | PW-T01 | 13 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/NoticiasPage.test.tsx` | Test nuevo | 13 tests: carga, estadísticas (total/críticas/alto valor), estado vacío, manejo de error (`detail` del backend y mensaje genérico), filtros (búsqueda/fuente/valor mínimo/fecha), botón "Actualizar", orden "Mayor valor"/"Más recientes", selección/deselección de noticia, render de categorías. Mockea `utils/api` (`api.get`), sin componente de mapa | Página sin cobertura | PW-T01 | 13 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-15):**
- `npm run test` → **32 archivos de test, 363 tests, todos pasando** (antes: 30 archivos, 337 tests).
- `npm run test:coverage` → `SutranPage.tsx` 100% statements/89.88% branch; `NoticiasPage.tsx` 89.81% statements/82.56% branch. Cobertura global de `frontend/src/`: statements 42.73%→**49.3%**, branches 31.81%→**39.72%**, funciones 37.91%→**43.71%**, líneas 45.4%→**52.02%** — salto grande porque ambos archivos eran grandes (402/410 líneas) y pasaron de 0% a ~100%.
- `npm run lint`/`npx tsc -b` → sin regresiones (26/15, 0 errores).
- No se encontraron bugs nuevos en estas 2 páginas durante la ronda.

**Estado de PW-T01:** se mantiene **"En progreso"**, pero **statements (49.3%), branches (39.72%, al borde), funciones (43.71%) y líneas (52.02%) ya están todos cerca o por encima del 40%** del criterio de éxito — el criterio pide "componentes críticos", no necesariamente el 100% de `frontend/src/`, así que el ítem podría considerarse cerca de cumplirse; se deja "En progreso" hasta confirmar explícitamente cuáles son los "componentes críticos" exactos y que todos ellos individualmente superen el 40%. Falta: `CopMap.tsx`/capas de mapa, paneles grandes de COP, y `MilitaresPage`/`SismosCnatUnificadoPage`.

---

## 41. Documentación OpenAPI — tercer lote de 6 routers (fuentes OSINT peruanas) — PW-D03 (2026-12-15, ronda 12)

Tercer avance del ítem `PW-D03`. Alcance: los 6 routers de fuentes OSINT peruanas restantes más centrales: `datacrim.py` (11), `bomberos.py` (4), `sutran.py` (4), `sismos.py` (2), `cnat.py` (2), `militares.py` (2) — 25 endpoints en total.

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/routes/datacrim.py` | Documentación | 11 endpoints (crime-types, years, departments, provinces, districts, heatmap, aggregated, year-totals, multi-year-totals, layer-count, update-info) | PW-D03 | OK |
| `backend/app/routes/bomberos.py` | Documentación | 4 endpoints (incidents, detalle, mapa, resumen de vehículos) | PW-D03 | OK |
| `backend/app/routes/sutran.py` | Documentación | 4 endpoints (alertas, comisarías, desprcar, rutas alternas) | PW-D03 | OK |
| `backend/app/routes/sismos.py` | Documentación | 2 endpoints (reportes, último) | PW-D03 | OK |
| `backend/app/routes/cnat.py` | Documentación | 2 endpoints (eventos, tsunami) | PW-D03 | OK |
| `backend/app/routes/militares.py` | Documentación | 2 endpoints | PW-D03 | OK |

**Nota de honestidad documentada por el agente:** ninguno de estos 25 endpoints lanza `HTTPException` real (todos capturan excepciones y devuelven payloads de fallback con código 200) — por eso ninguno recibió `responses={...}`, para no inventar códigos de error que no existen; ese comportamiento de "no levanta error, cae a un valor por defecto" quedó documentado en el `description` de cada uno. Ninguno de los 6 routers exige autenticación (solo el rate limiting global).

**Resultado de verificación (2026-12-15):**
- `ast.parse` sobre los 6 archivos → sin errores de sintaxis.
- Schema OpenAPI real generado sin error (217963 bytes serializados).
- `ruff check` → 61 hallazgos, idéntico al baseline comparado contra `HEAD` (mismo conteo por regla: B008=6, BLE001=30, FURB162=2, I001=6, S110=4, S112=1, UP045=12) — sin regresiones.

**Estado de PW-D03:** se mantiene **"En progreso"** — acumulado 106 endpoints (22+59+25) en 18 de los 29 routers totales. Quedan 11 routers pendientes: `nlp.py`, `activity.py`, `event_types.py`, `sources.py`, `entities.py`, `noticias.py`, `mapa.py`, `c2_enhanced.py`, `ml.py`, `files.py`, `admin.py`, `ai.py` (nota: el agente reportó 12 nombres contra 11 pendientes esperados — habrá que recontar al planificar el próximo lote, puede que alguno de estos ya tenga documentación parcial).

---

## 42. `npm audit fix` real — cierra el cabo suelto npm de RSK-010 (2026-12-15, ronda 12)

Cierra el cabo suelto explícito de RSK-010 que quedaba abierto tras la migración de `python-jose`→`PyJWT` (sección 33): "las dependencias npm del frontend siguen sin triar". Se verificó primero con `npm audit --audit-level=high --json` que había 17 vulnerabilidades reales (9 moderate, 7 high, 1 critical: `cross-spawn`, `brace-expansion`, `nanoid`, `react-router`, `react-router-dom`, `source-map-js`, `vite`, `zod`) y con `npm audit fix --dry-run` que las 17 se resolvían sin necesitar `--force` (actualizaciones semver-compatibles).

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/package-lock.json` | Dependencias | `npm audit fix` (sin `--force`): `react-router-dom`/`react-router` 7.18.1→7.18.7 (patch), `vite` 8.1.5→8.4.3 (minor), más dependencias transitivas de dev. Ningún paquete subió de versión MAJOR. `frontend/package.json` no cambió de texto (los rangos `^` ya permitían las versiones nuevas) | Resolver las 17 vulnerabilidades conocidas (incluida 1 crítica en `cross-spawn`) sin `--force` | RSK-010 | Ver "Resultado de verificación" | OK | `git checkout` del lockfile + `npm install` con las versiones anteriores |

**Resultado de verificación (2026-12-15):**
- `npm audit --audit-level=high --json` (segunda corrida) → **0 vulnerabilidades en todas las severidades** (confirmado también por el orquestador tras los cambios de la ronda).
- `npm run test` → 337 passed en el momento del fix (antes de que PW-T01 agregara sus 2 páginas nuevas en paralelo); confirmado por el orquestador al final de la ronda con el estado final: 363 passed.
- `npm run lint` → 26 errores/15 warnings, idénticos al baseline (ninguno causado por el update de dependencias).
- `npx tsc -b` → 0 errores.
- `npm run build` → build de producción exitoso con Vite 8.4.3, 1896 módulos transformados.
- `npm run test:e2e` → 8 passed, incluyendo los flujos que ejercitan `react-router-dom` en runtime (navegación tras login).

**Estado de RSK-010:** el hallazgo concreto de las 17 vulnerabilidades (incluida la crítica) queda **resuelto**, verificado con un segundo `npm audit` limpio. Riesgo residual explícito (no cerrado, es de fondo): `npm audit` solo cubre vulnerabilidades conocidas y reportadas en el momento de ejecución, no protege contra un paquete comprometido sin CVE todavía (supply-chain attack real); ningún escaneo adicional (SBOM, verificación de integridad de lockfile, Socket.dev) se corrió en esta tarea.

---

## 43. Testing de Frontend — `MilitaresPage`/`SismosCnatUnificadoPage` — últimas páginas OSINT sin test — PW-T01 (2026-12-15, ronda 13)

Decimotercera ronda del ítem `PW-T01`. Cubre las 2 últimas páginas grandes de fuentes OSINT sin ningún test, completando la cobertura de todo `components/pages/` orientado a fuentes de datos.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/pages/MilitaresPage.test.tsx` | Test nuevo | 14 tests: carga, render con contador y resumen por rama, casos vacío (sin filtros/con filtro activo)/error HTTP/error de red, filtros de búsqueda/fechas/valor mínimo (viajan al backend) y por rama (toggle + filtrado client-side adicional), orden "Mayor valor"/"Más recientes", botón "Actualizar", selección/deselección de noticia, enlace "Abrir" con `stopPropagation` | Página sin cobertura | PW-T01 | 14 pass | OK | Eliminar archivo |
| `frontend/src/components/pages/SismosCnatUnificadoPage.test.tsx` | Test nuevo | 21 tests: pestaña "sismos" (carga, render, error HTTP/red, filtros client-side de búsqueda/magnitud, refetch por año/fechas/botón, selección desde marcador y lista, panel de distribución, "Importar a COP") y pestaña "Tsunamis" (cambio de pestaña dispara fetch a `/cnat/eventos`, filtro de búsqueda, checkbox "Solo Perú", magnitud mínima, selección, panel de evaluaciones, importar a COP con severidad "crítico" para M≥7). Mockea `react-leaflet` (mismo patrón que `SutranPage.test.tsx`/`BomberosPage.test.tsx`); `leaflet` (usado directo vía `L.divIcon`/`L.latLngBounds`) NO se mockea porque solo construye objetos de configuración, sin tocar el DOM | Página sin cobertura; usa `react-leaflet` directamente | PW-T01 | 21 pass | OK | Eliminar archivo |

**Hallazgo real detectado (test de regresión agregado, NO corregido — candidato a ítem futuro):** en `SismosCnatUnificadoPage.tsx`, `getTsunamiLabel()` evalúa `includes("ALERTA")` antes que `includes("CANCELACI")`. Las evaluaciones reales de CNAT suelen tener el formato "Cancelación de Alerta de Tsunami", que contiene la subcadena "ALERTA" y por tanto siempre cae en la rama "ALERTA" (naranja) en vez de "Cancelada" (verde) — la rama "Cancelada" queda prácticamente muerta para ese formato de texto real. Se agregó un test que fija este comportamiento actual, marcado explícitamente como `[bug conocido]`, para que no pase inadvertido si se corrige el orden de las condiciones.

**Fix propio del orquestador durante la verificación (no del subagente):** el test nuevo tipaba el mock de `fetch` con un segundo parámetro `_init?: RequestInit` sin usarlo en el cuerpo, lo que introdujo 1 error nuevo de lint (`no-unused-vars`, 26→27) no detectado por el subagente en su propia corrida. Se corrigió usando el parámetro genérico de `vi.fn<(url: string, init?: RequestInit) => Promise<unknown>>((url) => {...})` en vez de declarar el segundo parámetro en la implementación — mantiene el tipado de 2 elementos en `.mock.calls` (necesario en 2 sitios de aserción) sin un parámetro sin usar. Verificado: lint vuelve a 26/15, `tsc -b` sigue en 0 errores, los 21 tests del archivo y la suite completa (398) siguen pasando.

**Resultado de verificación (2026-12-15):**
- `npm run test` → **34 archivos de test, 398 tests, todos pasando** (antes: 32 archivos, 363 tests).
- `npm run test:coverage` → `MilitaresPage.tsx` 94.28% statements/80.15% branch; `SismosCnatUnificadoPage.tsx` 89.26% statements/74.85% branch. Cobertura global de `frontend/src/`: statements 49.3%→**59.89%**, branches 39.72%→**50.39%**, funciones 43.71%→**52.63%**, líneas 52.02%→**62.32%** — salto grande por ser 2 páginas extensas (428/600 líneas) que pasaron de 0% a ~90%+.
- `npm run lint` → 26 errores/15 warnings tras el fix del orquestador (sin regresiones).
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"**, pero **las 4 métricas de cobertura global ya superan cómodamente el 40%** del criterio de éxito (59.89%/50.39%/52.63%/62.32%). Queda `CopMap.tsx`/capas de mapa y los paneles grandes de `components/cop/` sin cubrir — el gap restante más grande, concentrado en el módulo COP.

---

## 44. Flujo E2E de SITREP — PW-T02 (2026-12-15, ronda 13)

Amplía el ítem `PW-T02` más allá de su alcance mínimo (ya completo desde la ronda 9), hacia el flujo de SITREP mencionado como pendiente en notas de avance anteriores.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/e2e/sitrep.spec.ts` | Test nuevo | 3 tests: login → navegación a `/sitrep` → listado de reportes con contador; selección de un reporte de la lista → detalle (resumen, nivel de riesgo, texto completo); generar un SITREP nuevo → confirma el POST de generación y el refetch de la lista. Mockea `fetchSitreps`/`getReport`/`getReportText`/`generateSitrep` | Ampliar la cobertura E2E más allá del mínimo de auth→dashboard→eventos→alertas | PW-T02 | 3 pass (11 total con los 4 specs anteriores) | OK | Eliminar archivo |

Durante el desarrollo se corrigieron 2 selectores ambiguos reales (documentados por el propio subagente): `getByText("alto", { exact: true })` colisionaba con el badge corto de la lista y el de detalle (resuelto con una regex sobre el texto compuesto "Riesgo: alto"), y `getByText("SITREP GENERAL", { exact: false })` colisionaba por normalización de mayúsculas/minúsculas con el título del botón/heading (resuelto usando un substring único del cuerpo del reporte).

**Resultado de verificación (2026-12-15):**
- `npm run test:e2e` → **11 passed** (8 existentes + 3 nuevos de SITREP).
- `npm run test` (Vitest) → sin afectación (ver sección 43 para el resultado real).
- `npm run lint`/`npx tsc -b` → sin regresiones.

**Estado de PW-T02:** se mantiene **"En progreso"** (alcance mínimo ya completo desde la ronda 9, esta ronda es ampliación voluntaria). Queda fuera de esta ronda: descarga de PDF (requiere manejar `page.waitForEvent("download")`), copiar al portapapeles (requiere permisos de clipboard en Playwright), variantes de `scope` del selector de alcance, y los módulos de Recursos/Tareas sin cobertura E2E todavía.

---

## 45. Documentación OpenAPI — cuarto lote de 6 routers — PW-D03 (2026-12-15, ronda 13)

Cuarto avance del ítem `PW-D03`. Alcance: `ml.py` (3), `ai.py` (2), `admin.py` (7), `files.py` (5), `mapa.py` (1), `noticias.py` (2) — 19 endpoints en total (recontados exactamente por archivo; el total original aproximado de "6 routers" no cambia).

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/routes/ml.py` | Documentación | 3 endpoints (`/ml/classify`, `/ml/zero-shot`, `/ml/train`); `responses={400}` solo en `/train` (único que levanta `HTTPException` real) | PW-D03 | OK |
| `backend/app/routes/ai.py` | Documentación | 2 endpoints (`/ai/query`, `/ai/suggestions`); ambos exigen auth por endpoint, sin errores propios (fallback interno) | PW-D03 | OK |
| `backend/app/routes/admin.py` | Documentación | 7 endpoints (stats, stats/reset, pipeline-status, audit/recent, export/events, export/alerts, backup/status); todo el router exige rol admin, documentado 401/403 en cada uno | PW-D03 | OK |
| `backend/app/routes/files.py` | Documentación | 5 endpoints (upload, list, detalle, download, delete); `responses={400}` en upload (extensión/tamaño inválido, verificado) y `404` en los 3 que consultan por `file_id` | PW-D03 | OK |
| `backend/app/routes/mapa.py` | Documentación | 1 endpoint (`/mapa/marcadores`), documentando la agregación paralela de 4 fuentes con timeout de 30s y fallback silencioso por fuente | PW-D03 | OK |
| `backend/app/routes/noticias.py` | Documentación | 2 endpoints, documentando el efecto secundario real de persistencia (`upsert_event`) y el fallback a datos ya persistidos | PW-D03 | OK |

**Hallazgo de seguridad real detectado (no corregido, candidato a ítem futuro de `docs/audit/20_PENDING_WORK.md`/`17_RISK_REGISTER.md`):** en `files.py`, todo el router exige autenticación pero **sin restricción de rol adicional ni de autoría** — cualquier usuario autenticado puede descargar o borrar cualquier archivo subido por otro usuario (`file_service.delete_file`/`get_file_path` no filtran por `uploaded_by_id`). Confirmado leyendo el código real, no inventado; documentado explícitamente en la `description` del endpoint en vez de ocultarlo.

---

## 46. Fix de autorización real en `files.py` — cierra el hallazgo de seguridad de la sección 45 (2026-12-15, ronda 14)

Corrige el hallazgo real documentado al final de la sección 45: cualquier usuario autenticado podía borrar o descargar archivos subidos por otro usuario, sin chequeo de rol ni de autoría.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `backend/app/routes/files.py` | Fix de seguridad | `DELETE /files/{file_id}` ahora exige `current_user` y aplica: `is_owner = db_file.uploaded_by_id is not None and db_file.uploaded_by_id == current_user.id`, `is_admin = current_user.role == "admin"`; si ninguna de las 2 es cierta, `403 Forbidden` antes de borrar (si `uploaded_by_id` es `None` — archivo legado sin autor — se trata como "no autorizado" salvo admin). `GET /files/{file_id}/download` **se deja sin cambios de comportamiento**, por decisión de producto explícita: los archivos de evidencia de un incidente/evento son compartidos por todo el equipo del COP, no solo por quien los subió — restringir la descarga rompería ese flujo legítimo sin ganancia real de seguridad | El borrado es destructivo e irreversible (mayor riesgo); la descarga es un flujo de equipo legítimo que no debía romperse | Hallazgo sección 45 | 7 pass | OK | Quitar el chequeo `is_owner`/`is_admin` y el `403` (reintroduce el bug) |
| `backend/tests/routes/test_files.py` | Test nuevo | 7 tests: borrado requiere auth (401); el autor puede borrar su propio archivo; un admin puede borrar el archivo de otro usuario; un usuario no-autor no-admin recibe 403 (y `db.delete` no se invoca); un archivo sin autor registrado (`uploaded_by_id=None`) requiere admin; 404 si el archivo no existe; descarga sigue funcionando para cualquier usuario autenticado (test de regresión explícito, verificado byte a byte) | Confirmar el fix y la ausencia de regresión en descarga | Hallazgo sección 45 | 7 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-15):**
- `pytest tests/routes/test_files.py -v` → **7 passed**.
- `pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).
- `ruff check app/routes/files.py` → 14 errores (antes 13, +1 `B008` por el nuevo `Depends(get_current_user)` en `delete_file`, mismo patrón ya usado en `upload_file`) — consistente con lo esperado por el propio fix, sin categoría nueva de error.

**Estado del hallazgo:** cerrado para el riesgo concreto de borrado no autorizado. La descarga compartida queda documentada como decisión de producto intencional, no como vulnerabilidad pendiente.

---

## 47. Fix del bug de clasificación de CNAT + cobertura de 3 paneles de COP — PW-T01 (2026-12-15, ronda 14)

Decimocuarta ronda del ítem `PW-T01`. Corrige el hallazgo real documentado al final de la sección 43 y cubre 3 paneles pequeños de `components/cop/` sin ningún test previo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/pages/SismosCnatUnificadoPage.tsx` | Fix de bug | `getTsunamiLabel()`: se reordenan las 2 condiciones para evaluar `includes("CANCELACI")` antes que `includes("ALERTA")`. Ahora "Cancelación de Alerta de Tsunami" clasifica correctamente como "Cancelada" (verde) en vez de "ALERTA" (naranja) | El orden anterior hacía que la rama "Cancelada" fuera prácticamente inalcanzable para el formato de texto real de CNAT | PW-T01 | Ver test actualizado | OK | Revertir el orden de las 2 líneas (reintroduce el bug) |
| `frontend/src/components/pages/SismosCnatUnificadoPage.test.tsx` | Test actualizado | El test que antes documentaba el bug (marcado `[bug conocido]`) ahora confirma el comportamiento correcto, sin la marca | Confirmar el fix | PW-T01 | 21 pass (archivo completo) | OK | Revertir la aserción |
| `frontend/src/components/cop/CommandKpiCards.test.tsx` | Test nuevo | 4 tests: no renderiza sin `kpis`, render de las 6 tarjetas con valores correctos, `0` cuando falta una clave, estado `loading` muestra "..." sin exponer valores | Componente sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/RecommendationsPanel.test.tsx` | Test nuevo | 5 tests: no renderiza sin incidente/sin recomendaciones, render de lista con conteo de pendientes, marca visual de recomendaciones aplicadas (oculta botón descartar), click en "Descartar" llama a `dismissRecommendation(id)` del store | Componente sin cobertura | PW-T01 | 5 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/ResourcesPanel.test.tsx` | Test nuevo | 4 tests: estado vacío, render con campos opcionales presentes/ausentes, varios recursos con distintos estados | Componente sin cobertura | PW-T01 | 4 pass | OK | Eliminar archivo |

**Resultado de verificación (2026-12-15):**
- `npm run test` → **37 archivos de test, 411 tests, todos pasando** (antes: 34 archivos, 398 tests).
- `npm run test:coverage` → `CommandKpiCards.tsx`/`RecommendationsPanel.tsx` 100% statements/branch/funcs; `ResourcesPanel.tsx` 100% statements/funcs, 83.33% branch (fallback de ícono por defecto no ejercitado). Cobertura global de `frontend/src/`: statements 59.89%→**60.83%**, branches 50.39%→**51.88%**, funciones 52.63%→**53.92%**, líneas 62.32%→**63.17%**.
- `npm run lint`/`npx tsc -b`/`npm run test:e2e` (11 passed) → sin regresiones.

**Estado de PW-T01:** se mantiene **"En progreso"** (las 4 métricas siguen por encima del 40%). Ya no queda ningún hallazgo de bug conocido sin corregir. Queda `CopMap.tsx`/capas de mapa y los paneles grandes restantes de `components/cop/` (`LayerAdminPanel`, `CriticalAssetManager`, `LayerItemsManager`, `IncidentDetailDrawer`, `LayerRenderer`, etc.) como el gap más grande.

---

## 48. Documentación OpenAPI — quinto y último lote — PW-D03 completo (2026-12-15, ronda 14)

Quinto y último avance del ítem `PW-D03`. Alcance: `nlp.py` (1), `activity.py` (1), `event_types.py` (1), `sources.py` (2), `entities.py` (1) — 6 endpoints en total.

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/routes/nlp.py` | Documentación | 1 endpoint (`/nlp/analyze`); solo 401 por auth a nivel de router, sin errores propios | PW-D03 | OK |
| `backend/app/routes/activity.py` | Documentación | 1 endpoint (`/activity`); `Query(24, description=...)` agregado al parámetro `hours` | PW-D03 | OK |
| `backend/app/routes/event_types.py` | Documentación | 1 endpoint (`/event-types`); documentado el cacheo `@cached(ttl=120)` y el fallback de label/color | PW-D03 | OK |
| `backend/app/routes/sources.py` | Documentación | 2 endpoints; documentado el fallback a datos de ejemplo y que `trend` siempre es 0 (no implementado) | PW-D03 | OK |
| `backend/app/routes/entities.py` | Documentación | 1 endpoint; `Query(12, description=...)` agregado a `limit`; documentado que `type` siempre es `"GPE"` y el fallback Lima/Callao | PW-D03 | OK |

**Corrección de conteo (importante):** el directorio `backend/app/routes/` tiene en realidad **30 archivos de router** (no 29 como se venía asumiendo desde rondas anteriores) — confirmado contando tanto los archivos `.py` (excluyendo `__init__.py`) como las líneas `app.include_router(...)` en `app/main.py` (30 en ambos casos). El número "29" usado en las notas de avance de rondas 10-13 era impreciso.

**Resultado de verificación (2026-12-15):**
- `ast.parse` sobre los 5 archivos → sin errores.
- Schema OpenAPI real generado sin error (235041 bytes, confirmado también por el orquestador).
- `ruff check` → 10 hallazgos, idéntico al baseline (mismo desglose: I001=5, B008=5) — sin regresiones.
- `grep -L "summary=" backend/app/routes/*.py` (excluyendo `__init__.py`), corrido tanto por el agente como por el orquestador → **sin salida: los 30 routers reales ya tienen `summary=`**.

**Estado de PW-D03:** se mantiene **"En progreso"**, pero con el grueso del alcance mínimo cumplido: los 30 routers reales del proyecto (131 endpoints documentados en total a lo largo de 5 lotes) ya tienen `summary`/`description`/`responses` donde corresponde, y el schema OpenAPI/Swagger UI generado es completo y navegable. **No se marca "Cerrado"** porque el criterio de éxito también pide "ejemplos funcionales" de request/response, y eso no se hizo de forma sistemática (solo descripción textual del comportamiento en la mayoría de endpoints, sin `examples=` explícitos en los `Body`/`Query` más complejos) — queda como el único trabajo real pendiente del ítem para una ronda futura.

---

## 49. Testing de Frontend — `SitrepGenerator`/`FileUpload`/`CopToolbar` — PW-T01 (2026-12-15, ronda 15)

Decimoquinta ronda del ítem `PW-T01`. Cubre 3 paneles más de `components/cop/`, sin ningún test previo.

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/src/components/cop/SitrepGenerator.test.tsx` | Test nuevo | 9 tests: render por defecto (scope "general"), aparición condicional de inputs según scope ("region"/"threat"), `generateSitrep(scope, region, threatType)` con los argumentos correctos, callback `onGenerated` solo si la promesa resuelve `true`, estado "Generando..." con botón deshabilitado | Panel sin cobertura | PW-T01 | 9 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/FileUpload.test.tsx` | Test nuevo | 9 tests: fetch de lista al montar, estado vacío, render con tamaño formateado y miniatura/ícono según tipo MIME, subida exitosa/fallida, eliminación exitosa/fallida (con logs de error esperados). Mockea `filesService` completo | Panel sin cobertura | PW-T01 | 9 pass | OK | Eliminar archivo |
| `frontend/src/components/cop/CopToolbar.test.tsx` | Test nuevo | 12 tests: inputs/selects con valores desde `filters` del store, `setFilter`+`fetchIncidents()` en búsqueda/severidad/rango de tiempo, botón "Actualizar", toggle de pantalla completa, badge de notificaciones (0/singular/plural) | Panel sin cobertura | PW-T01 | 12 pass | OK | Eliminar archivo |

**Hallazgo preexistente señalado (no corregido, no nuevo):** `FileUpload.tsx:17` tiene un `react-hooks/set-state-in-effect` real (`setLoading(true)` síncrono dentro de un `useEffect`) — ya estaba ahí antes de esta ronda, solo se deja registrado.

**Hallazgo de infraestructura de testing corregido por el orquestador (no por el subagente):** se confirmó que el baseline histórico de "26 errores/15 warnings" de `npm run lint`, usado en todas las rondas desde que se bootstrapeó Vitest, estaba inflado en 4 warnings espurios: `frontend/eslint.config.js` solo ignoraba `dist`, no `coverage/` — cualquier corrida previa de `npm run test:coverage` que dejara esa carpeta en disco hacía que ESLint lintiara los archivos JS del reporte HTML generado (`block-navigation.js`, `prettify.js`, etc.), agregando 4 warnings falsos. Se agregó `'coverage'` a `globalIgnores(...)` en `frontend/eslint.config.js`; verificado que con la carpeta `coverage/` presente en disco, `npm run lint` ahora da consistentemente **26 errores/11 warnings** (el número real), sin importar si se corrió `test:coverage` antes o no. El baseline correcto de aquí en adelante es **26/11**, no 26/15.

**Resultado de verificación (2026-12-15):**
- `npm run test` → **40 archivos de test, 441 tests, todos pasando** (antes: 37 archivos, 411 tests).
- `npm run test:coverage` → `SitrepGenerator.tsx`/`CopToolbar.tsx` 100% statements/branch/funcs; `FileUpload.tsx` 95% statements/83.33% branch (rama del spinner "uploading" no ejercitada). Cobertura global de `frontend/src/`: statements 60.83%→**63.49%**, branches 51.88%→**53.65%**, funciones 53.92%→**56.82%**, líneas 63.17%→**65.83%**.
- `npm run lint` → **26/11** (ver corrección de baseline arriba) sin regresiones.
- `npx tsc -b` → 0 errores.

**Estado de PW-T01:** se mantiene **"En progreso"**. Queda `CopMap.tsx`/capas de mapa y los paneles grandes restantes de COP (`LayerAdminPanel`, `CriticalAssetManager`, `LayerItemsManager`, `IncidentDetailDrawer`, `LayerRenderer`, `LayerControlPanel`, `GeofenceLayer`, `CriticalAssetsLayer`, `CorrelationPanel`, `RiskScorePanel`) como el gap más grande.

---

## 50. Flujos E2E de Recursos y Tareas — PW-T02 (2026-12-15, ronda 15)

Amplía el ítem `PW-T02` más allá de su alcance mínimo (completo desde la ronda 9).

| Archivo | Tipo | Descripción | Razón | Ítem afectado | Test | Resultado | Reversión |
|---------|------|-------------|-------|----------------|------|-----------|-----------|
| `frontend/e2e/resources.spec.ts` | Test nuevo | 2 tests: listado de recursos con contador tras login; creación de un recurso nuevo con refetch de la lista | Ampliar cobertura E2E | PW-T02 | 2 pass | OK | Eliminar archivo |
| `frontend/e2e/tasks.spec.ts` | Test nuevo | 2 tests: listado de tareas con contador tras login; completar una tarea pendiente con refetch y cambio de estado visual | Ampliar cobertura E2E | PW-T02 | 2 pass (15 total con los 5 specs anteriores) | OK | Eliminar archivo |

Durante el desarrollo se corrigió el mismo tipo de selector ambiguo ya documentado en rondas anteriores (`getByText("Asignado"/"Alta"/"Completada", { exact: true })` colisionaba con `<option>` de un `<select>` de filtro) — resuelto con `page.locator("span.rounded-full", { hasText: ... })`, que solo matchea los badges.

**Resultado de verificación (2026-12-15):**
- `npm run test:e2e` → **15 passed** (11 existentes + 4 nuevos de Recursos/Tareas).
- `npm run test` (Vitest)/`npm run lint`/`npx tsc -b` → sin regresiones (ver sección 49 para el resultado real).

**Estado de PW-T02:** se mantiene **"En progreso"**. Falta cobertura E2E de los módulos de fuentes OSINT individuales (Bomberos, Sismos, Noticias, SUTRAN), Analítica de Riesgo, y el flujo de administración (usuarios/auditoría).

---

## 51. Primeros ejemplos explícitos de OpenAPI — `auth.py`/`raw_items.py` — PW-D03 (2026-12-15, ronda 15)

Primer avance sobre el único requisito real pendiente de `PW-D03`: ejemplos funcionales de request/response. Alcance: los 2 routers más relevantes para consumidores externos.

| Archivo | Tipo | Descripción | Ítem afectado | Resultado |
|---------|------|-------------|----------------|-----------|
| `backend/app/schemas/user.py` | Ejemplos | `model_config = ConfigDict(json_schema_extra={...})` (estilo Pydantic v2, evita el `RUF012` de ruff que sí dispara `class Config` con dict literal) en 7 schemas: `UserCreate`, `UserOut`, `LoginRequest`, `TokenResponse`, `ProfileUpdate`, `PasswordChange`, `RefreshRequest` — ejemplos reutilizados entre `auth.py` y `users.py` donde aplica | PW-D03 | OK |
| `backend/app/routes/auth.py` | Ejemplos | Los 7 endpoints reciben `content.example` en sus `responses={...}` ya existentes (401/403/429/400), más 3 códigos 200 nuevos que antes no tenían `responses` en absoluto (`/me/password`, `/refresh`, `/check`, que no usan `response_model`) | PW-D03 | OK |
| `backend/app/routes/raw_items.py` | Ejemplos | Los 5 endpoints reciben `content.example` en `responses`; 2 de ellos (`/alerts/realtime`, `/events/{event_id}/risk`) no tenían `responses=` en absoluto — se agregaron con ejemplos realistas tomados de la forma real de los datos en `risk_consumer.py`/`redis_cache.py` | PW-D03 | OK |

**Resultado de verificación (2026-12-15):**
- `ast.parse` sobre los 3 archivos → sin errores.
- Schema OpenAPI real generado sin error (235981/239061 bytes según las env vars usadas, confirmado por el agente y por el orquestador); confirmado por grep que los ejemplos nuevos aparecen en el JSON serializado.
- `pytest -k "auth"` → 23 passed, 3 failed (mismos 3 fallos preexistentes por infraestructura no disponible: Postgres real no corriendo, servidor HTTP real no levantado — no relacionados).
- `pytest -m "service or core"` → 14 passed, 2 failed (mismos 2 fallos preexistentes por `sentence_transformers` ausente).
- `ruff check` → 29 hallazgos, idéntico al baseline (confirmado por el agente y el orquestador) — un primer intento con `class Config: json_schema_extra = {...}` sí introdujo 7 `RUF012` nuevos, corregido migrando a `ConfigDict` antes de reportar.

**Estado de PW-D03:** se mantiene **"En progreso"**. Quedan 28 de los 30 routers sin ejemplos explícitos para rondas futuras.

---

## 52. Basemap sin API key — los mapas dejaron de mostrar "API KEY REQUIRED" (2026-12-19)

El proveedor de tiles usado por todos los mapas (CARTO `dark_all`, `rastertiles/dark_all` y `voyager`) pasó a exigir API key y devuelve un tile con el texto "API KEY REQUIRED" en vez del mapa. No era un bug de código, sino del proveedor. Verificado visualmente en el navegador; Esri World Dark Gray y OpenStreetMap sí sirven mapa real sin clave.

| Archivo | Tipo | Descripción | Razón | Test | Resultado | Reversión |
|---------|------|-------------|-------|------|-----------|-----------|
| `frontend/src/config/basemap.ts` | Config nueva | Basemap central: default Esri World Dark Gray (sin clave, `maxNativeZoom` 16), fallback OSM, y override por entorno Vite (`VITE_MAP_TILE_URL`, `VITE_MAP_TILE_ATTRIBUTION`, `VITE_MAP_TILE_MAX_ZOOM`, `VITE_MAP_API_KEY` que sustituye `{apiKey}`) | La URL estaba copiada en 8 sitios; cambiar de proveedor obligaba a tocarlos todos | `basemap.test.ts` | OK | Eliminar archivo |
| `frontend/src/components/map/BaseTileLayer.tsx` | Componente nuevo | Envuelve `TileLayer` de `react-leaflet`; tras 6 `tileerror` seguidos cambia a OSM. Solo usa `TileLayer`, sin hooks de mapa, para no romper los mocks de `react-leaflet` de los tests | Mejora: degradación automática si el proveedor falla | — | OK | Eliminar archivo |
| `CopMap.tsx`, `CrimeHeatmap.tsx`, `DelitoMap.tsx`, `BomberosPage.tsx`, `SutranPage.tsx`, `SismosCnatUnificadoPage.tsx` (2 usos) | Refactor | Cada `<TileLayer url=… attribution=…/>` de CARTO pasa a `<BaseTileLayer />` | Eliminar la dependencia hardcodeada del proveedor | tests existentes de Bomberos/Sutran/SismosCnat | OK | Restaurar los `TileLayer` de CARTO (volvería el problema) |
| `frontend/src/config/basemap.test.ts` | Test nuevo | 6 tests: default, override por entorno, sustitución de `{apiKey}`, fallback sin clave, zoom inválido, fallback OSM | Cubrir la resolución de configuración | 6 pass | OK | Eliminar archivo |
| `frontend/.env.example` | Doc nueva | Documenta las variables `VITE_MAP_*` (Vite lee `frontend/.env`, no el `.env` de la raíz) | Que el cambio de proveedor sea reproducible | — | OK | Eliminar archivo |

**Nota de uso:** Esri y OSM sirven para desarrollo/demo; para uso institucional en producción conviene un proveedor con clave propia o tiles auto-alojados, que se activa solo con las variables `VITE_MAP_*`. OSM aplica política de uso justo.

---

## 53. Caché de fuentes OSINT externas — la web dejó de tardar 2-10 s por pantalla (2026-12-19)

Diagnóstico medido en local: el frontend (Vite) carga una página en ~100 ms y los contenedores estaban ociosos; el cuello de botella era el backend. Cada pantalla OSINT llamaba a un endpoint que **raspaba en vivo la fuente externa en cada petición** y además ejecutaba `upsert_event` fila por fila dentro de la lectura. Tiempos antes → después (misma cantidad de datos): sismos 4.5–10 s → ~95 ms, militares 5 s → ~70 ms, bomberos 3–4.5 s → ~25 ms, noticias 2 s → ~25 ms, `/mapa/marcadores` 2.4 s → ~67 ms. La primera llamada tras expirar la caché sigue costando lo que tarde la fuente (la del IGP tarda ~4 s por sí sola).

| Archivo | Tipo | Descripción | Test | Reversión |
|---------|------|-------------|------|-----------|
| `backend/app/core/source_cache.py` | Módulo nuevo | Caché con TTL (memoria + Redis best-effort, circuito de 30 s si Redis cae). Stale-on-error (sirve el último dato bueno si la fuente falla o devuelve vacío), single-flight por clave, memoria de fallos de 20 s (evita esperar el timeout de una fuente caída en cada petición), copia independiente por llamada, tope de 500 claves. API: `source_cached` (decorador), `get_or_fetch`, `changed`/`mark_done` (evitar upserts repetidos). TTL: 120 s sismos/bomberos/tránsito, 300 s el resto | `backend/tests/core/test_source_cache.py` (20 tests) | Quitar los decoradores y el archivo |
| `services/sismos_service.py`, `bomberos_service.py`, `sutran_service.py`, `cnat_service.py`, `militares_service.py`, `noticias_service.py` | Caché | Se cachea la **capa cruda** de cada fuente (`_fetch_year_raw`, `fetch_incidents`, `fetch_alertas`, `_fetch_data`, `_fetch_all`, `fetch_noticias`…) para que los filtros de búsqueda/fechas se apliquen sobre datos ya cacheados sin multiplicar raspadas. `fetch_reportes` se separó en capa cruda por año + normalización/filtros; `cnat_service` ahora usa `_fetch_data()` en vez de `_fetch_html()`+`_extract_data()` | cubiertos por el helper | Quitar el decorador de cada función |
| `routes/sismos.py`, `bomberos.py`, `sutran.py`, `cnat.py`, `militares.py`, `noticias.py` | Optimización | `upsert_event`+`commit` solo se ejecutan si `changed()` (los datos difieren de lo último persistido con éxito); `mark_done()` tras el commit. El comportamiento de fallback a BD no cambia | — | Quitar `changed`/`mark_done` |
| `frontend/src/components/pages/SutranPage.tsx` | Fix de bug | `data?.numeros.x` → `data?.numeros?.x` (3 sitios). Con la fuente de SUTRAN caída el backend devuelve su fallback sin `numeros` y la página lanzaba `TypeError`, que tiraba el error boundary de la app hasta recargar | tests de la página (13 pass) | Quitar los 3 `?.` |

**Resultado de verificación (2026-12-19):** `pytest tests/core/test_source_cache.py tests/core/test_cached.py tests/routes/test_files.py` → 34 passed; `ruff` sin hallazgos nuevos en los archivos nuevos (solo 3 `BLE001` intencionales, Redis es best-effort como en `core/cached.py`); frontend `tsc -b` limpio y 75 tests de las 5 páginas OSINT pasando; medición en el navegador integrado tras reiniciar el backend y recarga limpia de Sismos, Bomberos, Militares, Noticias y SUTRAN sin errores.

**Hallazgos NO corregidos (a decidir aparte):**
- **SUTRAN no devuelve datos en esta máquina**: la fuente (`gis.sutran.gob.pe`) falla la verificación SSL (`self-signed certificate in certificate chain`), por lo que el backend cae a su fallback vacío. Puede ser el certificado del servidor o un antivirus/proxy que intercepta HTTPS; no se desactivó la verificación.
- `LayerRenderer.tsx` pasa `source_endpoint` (`/api/...`) a `api.get`, que ya antepone `/api` → peticiones `GET /api/api/...` con 404 en COP (capas vacías).
- `@cached` está colocado *encima* de `@router.get` en `kpis.py`, `entities.py`, `event_types.py`, `sources.py`, `cop.py`, por lo que no cachea nada; además su clave serializa todos los kwargs (incluido `db`).
- La suite `pytest -m "service or core"` completa se queda colgada en este entorno (probable espera a servicios reales); se ejecutaron solo los archivos relevantes con `--timeout`.
- `sqlalchemy` 2.1 en el venv usa por defecto el driver `psycopg` v3 con `postgresql://`; se ejecutó con `postgresql+psycopg2://` por variable de entorno (el `.env` sigue con `postgresql://`).
---

## 54. Lote 1 de la revisión de producción: seguridad crítica (2026-12-19)

Corrige los hallazgos PR-01, PR-02, PR-07, PR-10 (parcial), PR-12, PR-13, PR-29 y PR-45 de `22_PRODUCTION_READINESS.md`, agrupados como PW-R01 en `20_PENDING_WORK.md`. Solo código del backend: **no se tocó ningún archivo de producción** (compose, Dockerfile, nginx, CI, `.env*`). Sin commit; pendiente de revisión.

| Hallazgo | Cambio | Archivos |
|---|---|---|
| PR-01 | `/auth/register` ignora `role` y crea siempre `viewer`; descripción OpenAPI corregida | `routes/auth.py` |
| PR-02 | Routers `/sitrep` y `/c2` (enhanced) exigen autenticación a nivel de router. `/c2/seed-risk-demo` solo `admin` y deshabilitado si `ENV=production` | `routes/sitrep.py`, `routes/c2_enhanced.py` |
| PR-07 | Nueva dependencia `require_write_role(min_role)` en `core/auth.py`: autentica siempre y exige rol solo en POST/PUT/PATCH/DELETE. Aplicada a los routers `cop`, `c2_enhanced`, `sitrep`, `alerts`, `raw_items`, `ml`, `nlp` (analyst). `raw-items/ingest-demo` y `ml/train` requieren `admin` | `core/auth.py`, `routes/*.py` |
| PR-10 (parcial) | `get_current_user` y el WebSocket rechazan tokens que no sean `type == "access"` (un refresh token ya no sirve como access) | `core/auth.py`, `core/ws_auth.py` |
| PR-12 | El rate limiter Redis cae a memoria del proceso en lugar de dejar pasar todo; reintenta Redis cada 30 s; el cliente solo se guarda si el ping fue correcto (antes se guardaba roto) | `core/rate_limiter.py` |
| PR-13 | `check_login_failed_limit` solo **lee** el contador; `record_login_failure` es el único incremento; un login correcto limpia el contador (`reset_login_failures`) | `core/rate_limiter.py`, `routes/auth.py` |
| PR-29 | `:embedding::vector` (no enlazable con `text()`) → `CAST(:embedding AS vector)` | `services/rag_service.py` |
| PR-45 | `DELETE /files/{id}` recibe `uuid.UUID`: un id inválido da 422, no 500 | `routes/files.py` |

**Pruebas:**
- Nuevo `backend/tests/routes/test_security_hardening.py` (22 casos): autenticación de SITREP/C2, viewer no escribe (403), analyst sí supera el guardia, `ml/train` e `ingest-demo` solo admin, refresh token rechazado como access, id no UUID → 422, rate limiter en memoria cuando Redis cae, lockout que cuenta solo fallos y se limpia con login correcto.
- Actualizados: `routes/test_auth.py::test_register_success` (ahora pide `admin` y espera `viewer`), `core/test_rate_limiter.py::test_get_remaining_redis_error` (clave propia para no compartir estado).
- Nuevo `backend/tests/routes/conftest.py`: limpia antes de cada test los contadores de rate limit de `testclient`. Sin esto, la segunda ejecución dentro de la ventana recibía 429 (ver QA-3 en `22_PRODUCTION_READINESS.md`).
- Resultado (base `osint_db_test`, `HF_HUB_OFFLINE=1`): `pytest tests` → **241 pasan, 19 fallan, 3 omitidos**. Los 19 fallos son los mismos de la revisión previa, no introducidos aquí: 12 tests que descargan el modelo de HuggingFace (QA-1), 6 de `test_e2e.py` (QA-9) y `test_health_detailed` (QA-9). Antes del lote: 220 pasan y 20 fallan según la revisión (con los 22 tests nuevos el conteo sube).
- `ruff --select F821,F811,E9` sobre los archivos tocados: sin errores nuevos (el único aviso, F841 en `rag_service.py:271`, ya existía).

**Pendiente dentro del Lote 1 (no cerrado):**
- PR-10: falta la revocación real (invalidar tokens al cambiar contraseña o desactivar usuario) con un `token_version` en el modelo y una migración; y reducir el access token de 24 h. Requiere cambio de esquema, por eso no se hizo aquí.
- `/files` (subida y descarga) sigue accesible a cualquier rol autenticado; la revisión no lo pidió, se deja para decisión.
- El backend de desarrollo que corre en `:8001` todavía ejecuta el código anterior: hace falta reiniciarlo para que los cambios tengan efecto en vivo.
- Sin commit.

---

## 55. Lote 3 de la revisión de producción: Datacrim responde aunque ArcGIS del INEI esté caído (PR-16, 2026-12-20)

Causa: `datacrim_service.py` consultaba el ArcGIS del INEI en cada petición, sin caché, con `TIMEOUT = 30` y en serie (8 capas por año). Con la fuente caída, `/datacrim/years` tardaba más de 200 s y la pantalla de inicio no cargaba.

Cambios (`backend/app/services/datacrim_service.py`):
- `TIMEOUT` pasa a `(5, 10)` s (conexión, lectura).
- Cortacircuitos: tras un `Timeout` o `ConnectionError` no se vuelve a consultar ArcGIS durante 30 s (`ARCGIS_BREAKER_SECONDS`). Errores que no son de conexión (JSON inválido) no lo activan.
- Caché con `source_cached("datacrim", TTL_SLOW)` (5 min) en `get_available_years`, `fetch_year_totals`, `fetch_multi_year_totals`, `fetch_crime_data`, `fetch_aggregated_by_dept`, `fetch_provinces` y `fetch_districts`. Si la fuente falla, se sirve el último dato bueno (stale-on-error).

Pruebas: nuevo `backend/tests/core/test_datacrim_resilience.py` (7 casos: timeout, cortacircuitos, expiración del cortacircuitos, errores que no lo activan, caché, stale-on-error). `tests/core/test_source_cache.py` sigue verde: 27 pasan en total.

En vivo (backend dev reiniciado, ArcGIS caído): `/datacrim/years` pasa de >200 s a 5,1 s en frío y 0,01 s en caliente. La respuesta es `{"years":[]}`: la lista vacía refleja que la fuente no responde, no un fallo de la app. El aviso al usuario de que la fuente está caída queda pendiente.

Pendiente: mostrar en la interfaz que la fuente está caída en vez de una lista vacía.

---

## 56. Lote 3: mapa táctico COP vuelve a pintar capas (PR-15, 2026-12-20)

Causas (dos, independientes):
1. Los `source_endpoint` por defecto del COP (`cop_service.py`) empiezan con `/api/...` y `api.get` antepone `/api`: la petición iba a `/api/api/...` y daba 404.
2. Las fuentes devuelven objetos envoltorio, no listas: `{reportes:[...]}` (sismos), `{eventos:[...]}` (CNAT), `{incidents:[...]}` (bomberos) y SUTRAN agrupa por estado `{normal, restringido, interrumpido}`. El renderizador hacía `data.map` sobre un objeto y las coordenadas venían como `latitud/longitud`.

Cambios (frontend):
- `frontend/src/services/layerData.service.ts`: `normalizeEndpoint` quita el `/api` duplicado; `extractItems` desenvuelve la lista (incluye los buckets de SUTRAN).
- `frontend/src/components/cop/LayerRenderer.tsx`: acepta también `latitud/longitud`.

Verificación:
- `layerData.service.test.ts`: 4 casos nuevos (prefijo, envoltorio de sismos, buckets de SUTRAN, objeto sin listas). Con los tests de `src/components/cop`: 60 pasan en 10 archivos. `tsc -b` sin errores.
- En vivo, a través del proxy de Vite: `/api/sutran/alertas` y `/api/sismos/reportes` → 200; `/api/api/...` → 404.

Pendiente: la comprobación visual del mapa necesita iniciar sesión en el COP; no se hizo porque no hay credenciales de prueba en este turno.

---

## 57. Lote 3: la caché de fuentes ya no serializa las lecturas (PR-18, 2026-12-20)

Causa: `source_cache._read` decodificaba el JSON de un acierto dentro de `_mem_lock`, el lock global de la caché. Con concurrencia, todas las lecturas esperaban a la que estuviera decodificando.

Cambio (`backend/app/core/source_cache.py`): bajo el lock solo se copia el texto; el `json.loads` se hace fuera.

Verificación:
- Nuevo test `test_json_decode_happens_outside_global_lock` en `tests/core/test_source_cache.py`: comprueba que `json.loads` nunca corre con el lock tomado. Con la caché: 28 pasan entre `test_source_cache.py` y `test_datacrim_resilience.py`.
- En vivo, `/sismos/reportes` (630 KB, en caché), 40 peticiones con concurrencia 20: antes p95 0,316 s; después p95 0,024 s en la segunda corrida (la primera tras reiniciar dio 0,256 s con la memoria vacía).

Matiz: el informe cita p95 > 4 s en el mapa y el dashboard con 20 concurrentes. No lo reproduje con este endpoint, que es más pequeño; la mejora medida es real pero menor que la cifra del informe. Falta medir el mapa y el dashboard.

---

## 58. Lote 3: sismos, CNAT y noticias responden aunque la BD falle al persistir (PR-24, 2026-12-20)

Causa: en `/sismos/reportes`, `/cnat/eventos` y `/noticias/`, el bucle de `upsert_event` estaba fuera del `try` que envuelve el `commit`. Con la BD caída, la excepción subía y la ruta respondía 500, aunque la fuente externa hubiera respondido.

Cambio (`backend/app/routes/sismos.py`, `cnat.py`, `noticias.py`): el bucle de `upsert_event` y el `commit` van dentro del mismo `try`; el fallo se registra con `logger.warning` y se hace `rollback`. La ruta sigue devolviendo los datos de la fuente.

Verificación:
- Nuevo `backend/tests/routes/test_external_persistence_resilience.py` (3 casos, uno por ruta, con una BD simulada que falla en cada operación). Con el código anterior: 3 fallan. Con el cambio: 3 pasan.
- `pytest tests/routes tests/core`: 108 pasan.
- No se probó con la BD real caída.

---

## 59. Lote 3: al vencer el TTL se sirve el dato viejo y se recarga en segundo plano (PR-30, 2026-12-20)

Causa: al vencer el TTL de una fuente, la siguiente petición esperaba el raspado completo (dashboard 12,7 s, militares 4,6 s). Además `/sutran/rutas-alternas` (25 s) no tenía caché.

Cambios:
- `backend/app/core/source_cache.py`: **stale-while-revalidate**. Si el dato fresco venció pero hay copia vieja, se devuelve al instante y se lanza una recarga en un hilo. Una sola recarga por clave (single-flight). Si la recarga falla o vuelve vacía, se conserva el dato viejo. `wait_refreshes()` para tests.
- `backend/app/services/sutran_service.py`: `fetch_rutas_alternas` con `@source_cached("sutran.rutas_alternas", TTL_SLOW)`.
- `tests/core/test_source_cache.py`: el test `test_expires_after_ttl` codificaba el comportamiento anterior (esperar el raspado al vencer). Se ajustó al nuevo contrato. Se agregan tres casos: respuesta inmediata con recarga en segundo plano, single-flight con 5 peticiones concurrentes y conservación del dato viejo si la recarga falla.

Verificación:
- `pytest tests/core tests/routes`: 111 pasan.
- En vivo, `/sutran/rutas-alternas`: primera llamada 16,6 s (fuente lenta, sin caché aún), segunda 0,01 s.

Pendiente:
- La revalidación real tras vencer el TTL de 5 min no se probó en vivo; la cubren las pruebas unitarias.
- El dashboard (12,7 s) usa la caché de rutas `@cached` (`core/cached.py`), que no tiene revalidación en segundo plano. No se cambió; sigue pendiente de decidir.

---

## 60. Lote 3: pipeline Kafka sin rebalanceo perpetuo (PR-14, 2026-12-20)

Causas:
1. `consumer_timeout_ms=1000`: el iterador de `for message in consumer` termina tras 1 s sin mensajes. El bucle externo creaba otro `KafkaConsumer` en cada vuelta sin cerrar el anterior: conexiones acumuladas y rebalanceo cada segundo (34 conexiones abiertas en la revisión).
2. Las tres etapas compartían `group_id="osint-intel-pipeline"` aunque cada una lee un topic distinto.

Cambios (backend):
- `app/core/kafka_config.py`: `CONSUMER_GROUPS` con un grupo por etapa (`osint-intel-nlp`, `osint-intel-event`, `osint-intel-risk`).
- `app/core/kafka_consumer.py`: `get_consumer(topic, group_id=...)` y `close_consumer(consumer)` seguro.
- `app/services/streaming/nlp_consumer.py`, `event_consumer.py`, `risk_consumer.py`: el consumidor se crea una vez y se reutiliza cuando el iterador termina por timeout. Solo se cierra y se recrea tras un error, con 10 s de espera.

Verificación:
- Nuevo `tests/core/test_kafka_pipeline_consumers.py` (10 casos con un consumidor simulado): no se recrea en cada vuelta, se cierra y recrea tras un error, cada etapa usa su grupo, y los grupos son distintos. Pasan los 10.
- Límite: al ejecutar los tests contra el código anterior, el módulo no llega a importar (falta `CONSUMER_GROUPS`), así que no aísla por sí solo el comportamiento viejo.
- En vivo, tras reiniciar el backend y esperar 60 s: `osint-intel-nlp`, `osint-intel-event` y `osint-intel-risk` tienen un miembro cada uno, asignado a su partición, y sin rebalanceo. Antes: 6 miembros sin particiones.

Pendiente:
- No se verificó el flujo raw-items → NLP → eventos → riesgo → alertas: los topics están vacíos (offset final 0).
- Cambiar el grupo hace que, con `auto_offset_reset=earliest`, cada etapa vuelva a leer el topic desde el inicio. En producción con datos existentes habrá reprocesamiento; los upserts lo hacen en gran parte idempotente, pero conviene planificarlo.
- El grupo antiguo `osint-intel-pipeline` quedó sin miembros. Borrarlo requiere tu OK.

---

## 61. Lote 3: WebSockets en desarrollo y keepalive (PR-25, 2026-12-20)

Causas:
1. `vite.config.ts` solo reenviaba `/api`. El frontend abre `/ws` y `/c2/ws` en el mismo origen y pide `/uploads`: en desarrollo no llegaban eventos en vivo.
2. Los endpoints `/ws` y `/c2/ws` solo envían cuando hay un evento, y el frontend no envía nada. Sin tráfico, nginx corta la conexión al cumplirse `proxy_read_timeout` (60 s por defecto).

Cambios:
- `frontend/vite.config.ts`: proxy `/ws` y `/c2/ws` con `ws: true`, y `/uploads`. El destino sale de `VITE_API_TARGET`, igual que `/api`.
- `backend/app/services/websocket_manager.py`: `heartbeat(websocket)` envía `{"type":"ping"}` cada `WS_HEARTBEAT_SECONDS` (25 s). Termina al cancelarse o si el envío falla.
- `backend/app/main.py`: en `/ws` y `/c2/ws` se lanza el heartbeat junto al bucle de lectura y se cancela al cerrar.
- `frontend/src/store/useWebSocketStore.ts`: descarta `ping` antes de guardarlo en el registro de eventos.

Verificación:
- En vivo, a través de Vite (`localhost:3000`): handshake a `/ws?token=invalido` y `/c2/ws?token=invalido` responde 403 del backend (no el index de Vite); `/uploads/...` responde 404 JSON del backend.
- `pytest tests/core tests/routes`: 124 pasan (incluye 3 nuevos de heartbeat). `vitest run src/store`: 155 pasan. `tsc -b`: sin errores.
- Aviso de ruff F811 en `main.py` (variable `user` en los endpoints WebSocket): ya existía en el commit anterior; no se tocó.

Pendiente (requiere OK, archivo de producción):
- `frontend/nginx.conf`: agregar `proxy_read_timeout 3600s; proxy_send_timeout 3600s;` a `/ws` y `/c2/ws`. Con el heartbeat, el timeout de 60 s ya no debería cortar conexiones sanas, pero nginx sigue sin timeout explícito.

No verificado en vivo:
- Un handshake exitoso (101) y la recepción de un ping real: requiere un token válido y no se usaron credenciales.

Diff de producción aplicado (PR-25): `frontend/nginx.conf` agrega `proxy_read_timeout 3600s` y `proxy_send_timeout 3600s` a `/ws` y `/c2/ws`. `nginx -t` en `nginx:1.27-alpine` pasa y la directiva aparece dos veces en la configuración final. Sin commit.

---

## 62. Lote 3: SUTRAN por HTTP (PR-17, decisión del usuario, 2026-12-20)

Causa: `gis.sutran.gob.pe` presenta por HTTPS un certificado autofirmado de un firewall WatchGuard; la verificación TLS falla (curl: código 60). Por HTTP los endpoints responden 200 sin redirecciones.

Decisión: el usuario eligió HTTP. Riesgo aceptado: sin TLS, la respuesta puede alterarse en tránsito. Los datos son públicos y no hay credenciales en esa conexión.

Cambio: `backend/app/services/sutran_service.py`, `BASE = "http://gis.sutran.gob.pe/alerta_sutran"`, con comentario que explica la decisión. Tests `tests/routes` y `tests/core`: 124 pasan.

En vivo (backend dev reiniciado):
- `/sutran/alertas`: 200 con datos reales (registros `SIGEA-…` con carretera y kilómetro). Antes mostraba "0 alertas" cuando la fuente fallaba.
- `/sutran/comisarias`: `[]` y `/sutran/rutas-alternas`: `{}`. No se distingue si la fuente está vacía o si el servicio devuelve vacío ante un error. Pendiente de revisar.
- Sin errores SSL en el log.

Pendiente:
- Revisar si `comisarias` y `rutas-alternas` vacíos son de la fuente o de un error silenciado.
- Reconsiderar HTTPS cuando el proveedor corrija el certificado; el riesgo de HTTP queda documentado.

### Revisión de los vacíos de SUTRAN (2026-12-20)

- `/sutran/comisarias`: la fuente responde `[]` (13 bytes, con BOM). Es una respuesta válida: no hay comisarías registradas en ese momento. No es un error.
- `/sutran/rutas-alternas`: la fuente responde solo dos BOM (`﻿﻿`, 6 bytes) con HTTP 200. No es JSON, así que el servicio devuelve la FeatureCollection vacía. Sin embargo, el `except` lo hacía en silencio. Causa en la fuente: no devuelve contenido para ese método; no se puede corregir desde la app.

Cambio: `sutran_service.py` registra `logger.warning` (con traza) en los tres `except` (comisarias, desprcar y rutas alternas). El comportamiento de retorno no cambia. Nuevo `tests/core/test_sutran_empty_sources.py` (3 casos). `pytest tests/core tests/routes`: 127 pasan.

Pendiente: decidir si la UI debe mostrar "fuente sin datos" en rutas alternas.

## 63. Lote 4: calidad y CI (avance, 2026-12-20)

### PR-31: `@cached` mal colocado (cache nunca activa)
- Causa: `@cached` estaba encima de `@router.get`; FastAPI registra la función sin envolver y la caché no se consultaba nunca.
- Cambio: el orden se invierte en `kpis.py`, `entities.py`, `event_types.py`, `sources.py` y `cop.py` (`/kpis`). En `app/core/cached.py`: la clave excluye `db` (la sesión no es serializable ni identifica la respuesta), `json.dumps(default=str)` del valor se reemplaza por `jsonable_encoder` (modelos Pydantic y fechas), y la clave usa `default=str` en kwargs.
- Pruebas: `tests/core/test_cached.py` +2 casos (`db` fuera de la clave, serialización Pydantic). `pytest tests/core tests/routes`: 127 pasan.
- Pendiente: medir en vivo la mejora en `/kpis` y `/entities` (requiere token; no se usaron credenciales).

### PR-46: `toLocaleString()` sin locale
- `frontend/src/components/pages/DelitoUnificadoPage.tsx`: `total.toLocaleString("es-PE")`. `DelitoUnificadoPage.test.tsx`: 16 pasan.
- Otras llamadas `toLocaleString()` sin locale en `CrimeHeatmap`, `DelitoMap`, `AuditPage`, `UsersPage`, `SitrepPage` y `TasksPage`: fuera del alcance de PR-46, pendientes.

### Verificación de frontend
- `tsc -b`: sin errores. `vitest run` completo: 41 archivos, 451 pruebas pasan.

### Pendiente del lote
- PR-34 (`npm run lint`): 26 errores y 11 avisos. Desglose: 9 `no-explicit-any`, 1 `no-unused-vars`, 2 `react-hooks/immutability` (función usada antes de declararse), 13 `react-hooks/set-state-in-effect` y 11 `exhaustive-deps`. Los 13 y 11 exigen refactorizar efectos de carga de datos en unos 20 componentes sin tests que los respalden: se hacen en un lote aparte.
- PR-20 (suite no hermética): pendiente.
- PR-19 (CI en rojo): cambios en `.github/workflows/ci.yml`, archivo de producción; requiere OK por diff.

## 64. Lote 4: CI en rojo (PR-19, avance 2026-12-20)

Diagnóstico del CI (`.github/workflows/ci.yml`), por job:
- `backend-lint`, `ruff check app/`: sin configuración, el resultado depende de la versión de ruff (CI instala la última). Con reglas críticas fijadas (E9, F): 11 hallazgos, todos corregidos aquí.
- `backend-lint`, `ruff format --check app/`: 98 archivos sin formatear. Requiere un commit de formato masivo propio; no se hizo.
- `backend-lint`, `mypy app/`: sin `--explicit-package-bases` falla con "Source file found twice" (`app/utils/time_utils.py`); con esa opción, 216 errores de tipos en 42 archivos. Bloqueante sólo si se decide tiparlo.
- `frontend-lint`, `npm run lint`: 26 errores (PR-34). Bloquea el job y todos los que dependen de él (docker-build, integration-test, cd-publish-images).
- `backend-test`: sólo corre si `backend-lint` pasa; incluye tests no herméticos (PR-20, 19 fallos previos en la corrida local completa).
- `integration-test`: `docker compose` lee `./backend/.env` (`env_file`), que no existe en el runner (gitignored).

Cambios aplicados (código, no producción):
- `backend/ruff.toml` (nuevo): `[lint] select = ["E9", "F"]`. Fija el alcance bloqueante para que no dependa de la versión.
- F401 (8): imports sin uso en `core/ws_auth.py`, `main.py`, `routes/ai.py`, `routes/alerts.py`, `routes/raw_items.py`, `services/seed_risk_demo.py`.
- F811 (2): en `main.py`, las variables locales `user` tapaban el import de `app.models.user` dentro de `/ws` y `/c2/ws`. Renombradas a `ws_user`; el comportamiento no cambia.
- F841 (1): `rag_service.py`, instancia `RagContext()` sin uso eliminada.

Verificación: `ruff check app/` (con `ruff.toml`) pasa; `pytest tests/core tests/routes`: 129 pasan.

Pendiente (requiere OK por diff, archivo de producción `ci.yml`):
1. `backend-lint`: quitar el paso `ruff format --check` (o `continue-on-error`) y pasar `--explicit-package-bases` a mypy con `continue-on-error: true`.
2. `integration-test`: copiar `backend/.env.example` a `backend/.env` antes de `docker compose up` (sólo dentro del runner).
3. Fijar la versión de ruff en `pip install` (la del entorno local).

Dependencias externas para que el CI quede en verde: PR-34 (lint frontend) y PR-20 (suite de backend).

### Diff de `.github/workflows/ci.yml` aplicado (PR-19, aprobado por el usuario)
1. `backend-lint`: se quitó `ruff format --check app/`. `mypy` pasa a paso con nombre, `continue-on-error: true`, y usa `--explicit-package-bases`.
2. `integration-test`: nuevo paso `cp backend/.env.example backend/.env` antes de `docker compose up`, sólo en el runner.
Verificado: el YAML parsea y los pasos quedan en el orden esperado. No verificado: una corrida real en GitHub (requiere push).
Pendiente de PR-19: fijar la versión de ruff en `pip install` (no aprobado aún); PR-34 (lint frontend) y PR-20 (suite backend) siguen bloqueando el CI en verde.

## 65. Lote 4: lint del frontend (PR-34, 2026-12-20)

Resultado: `npm run lint` pasa sin errores (antes 26 errores y 11 avisos). Quedan 13 avisos `react-hooks/exhaustive-deps`, que no bloquean.

Causa de los errores `react-hooks/set-state-in-effect`: la regla marca cualquier llamada desde un efecto a una función que llama a `setState`, incluso si la llamada es asíncrona. El patrón de carga de casi todas las páginas caía ahí.

Solución: hook `frontend/src/hooks/useLoad.ts`. El efecto sólo lanza la petición; el estado se escribe en el callback de respuesta. `loading` es true mientras la clave de dependencias no tiene respuesta; los datos anteriores se conservan durante la recarga; las respuestas obsoletas se descartan; `enabled` evita peticiones de una vista inactiva. Pruebas: `src/hooks/useLoad.test.ts` (5).

Páginas y componentes migrados: `AuditPage`, `BomberosPage` (filtro pasa a `useMemo`), `MilitaresPage`, `NoticiasPage`, `SismosCnatUnificadoPage` (dos cargas con `enabled` por vista), `SutranPage`, `TasksPage` (el formulario se inicializa al abrirlo, no en un efecto), `CorrelationPanel`, `DecisionLogPanel`, `FileUpload`, `CriticalAssetManager` (wrapper que monta el diálogo sólo abierto) y `LiveAlertToast` (suscripción al store).

Cambios de comportamiento que conviene conocer:
- `FileUpload`: tras subir o borrar, la lista se recarga desde el servidor en lugar de editarse localmente. Dos pruebas ajustaron el mock de `list` para reflejar el estado posterior.
- `LiveAlertToast`: un evento ya presente al montar no genera aviso; antes sí.
- `CriticalAssetManager`: al reabrir sin activo a editar, el formulario queda vacío (antes conservaba lo último editado).
- Errores de carga: las páginas que antes conservaban los datos previos al fallar ahora muestran lista vacía.

Verificación: `tsc -b` sin errores; `npm run lint` exit 0; `npm run build` exit 0; `vitest run` en la suite completa (ver resultado de la corrida).

Pendiente: PR-20 (suite de backend no hermética) bloquea `backend-test`; los 13 avisos `exhaustive-deps` quedan como deuda menor.

## 66. Lote 4: suite de backend hermética (PR-20, 2026-12-20)

Estado previo: la corrida completa se colgaba en `test_nlp_consumer` (timeout) y, tras corregirlo, quedaban 19 fallos.

Causas y cambios:
- **Cuelgue (causado por PR-14, Lote 3):** el consumidor NLP ahora se reutiliza entre vueltas; el test seguía el contrato antiguo (segunda llamada a `get_consumer` como corte) y el `while True` giraba sin fin. Corregido el test: `_StopLoop` pasa a `BaseException` (no la captura el `except Exception` del consumer) y el corte sale de la propia iteración. El código de producción no cambia: Kafka devuelve un iterable vacío tras el timeout y el loop sigue.
- **12 tests de modelos HuggingFace** (`test_classifier_trainer`, `test_event_classifier`, `test_metrics`, `test_rag_service`): marcados `@pytest.mark.hf_model`. Se omiten salvo `OSINT_HF_MODELS=1`; el modelo `sentence-transformers/all-MiniLM-L6-v2` no está en caché en este equipo.
- **6 tests de `test_e2e.py`**: requieren un servidor vivo en `API_BASE` y escriben datos. Se omiten salvo `OSINT_E2E=1`.
- **`test_health_detailed`**: el endpoint `/health/detailed` no existe en la app; el test apunta ahora a `/health`.
- **3 tests de WebSocket** eran stubs vacíos marcados como omitidos. Reemplazados por pruebas reales de `broadcast` (envío a todos, descarte de conexiones caídas, lista vacía). Requieren `pytest-asyncio`, que el CI ya instala.
- **Redis compartido:** `tests/conftest.py` usa la db 15 por defecto, separada de la db 0 de desarrollo.

Lógica de omisión: `tests/conftest.py` (`pytest_collection_modifyitems`); marcadores registrados en `pytest.ini`.

Verificación: `pytest tests` completo: **276 pasan, 19 omitidos (opt-in), 0 fallos**, en ~15 s (antes: cuelgue). Con `pytest-asyncio` instalado en el venv local.

Pendiente:
- `RATE_LIMIT_ENABLED` está declarado en `config.py` y en `conftest.py`, pero ningún módulo de la app lo lee: el rate limiter siempre está activo. No se conectó porque cambiaría el comportamiento de producción.
- `.github/workflows/ci.yml` (archivo de producción, requiere OK por diff): (a) la línea de `integration-test` que hace `curl .../health/detailed` fallará porque el endpoint no existe; cambiar a `/health`. (b) `REDIS_URL: .../0` en el job de tests sobrescribe la db 15; no afecta el resultado porque el job tiene su propio servicio Redis.
- Los modelos se pueden ejecutar con `OSINT_HF_MODELS=1` después de cachear `all-MiniLM-L6-v2`; no se verificó en esta sesión.
- Imports sin uso preexistentes en tests (`conftest.py`, `test_websocket_manager.py`, `test_integration.py`): fuera del alcance de lint del CI.

### Diff de `.github/workflows/ci.yml` aplicado: integración (PR-20, aprobado por el usuario)
- `integration-test`, paso "Verify API endpoints": `curl .../health/detailed` → `curl .../health/live`. `/health/detailed` no existe en la app; `/health/live` existe (`backend/app/routes/health.py`) y no se verificaba en CI.
- Verificado: el YAML parsea. No verificado: una corrida real en GitHub (requiere push).

## 67. CI: fallo de `npm run test` en GitHub Actions (2026-12-20)

Síntoma: el job "Frontend - Lint & Build" fallaba en `npm run test` (tests fallaban al cargar, no por aserciones). Los logs requieren permisos de admin; se diagnosticó reproduciendo el paso en una copia limpia con `npm ci --legacy-peer-deps`.

Causa: `@testing-library/jest-dom` necesita `@testing-library/dom` como peer, pero el paquete no estaba declarado en `package.json`. En el equipo local existía como dependencia transitiva; con `npm ci --legacy-peer-deps` no se instala y todos los archivos que cargan `jest-dom` fallaban con "Cannot find package '@testing-library/dom'" (22 archivos).

Cambio: `frontend/package.json` declara `@testing-library/dom@^10.4.2` en devDependencies (misma versión que se resolvía localmente) y se actualizó `package-lock.json`.

Verificado en copia limpia: `npm ci --legacy-peer-deps` y `npm run test` → 42 archivos, 456 pruebas pasan. `npm run build` → exit 0.

## 68. CI y frontend: Node 20 → 22 (aprobado por el usuario)

Causa: Vitest 5, undici y jsdom exigen Node ≥ 22.12. Con Node 20 el job "Frontend - Lint & Build" falla en `npm run test` con "Failed to start forks worker" (0 pruebas ejecutadas).

Cambios aplicados (archivos de producción, cada uno con OK explícito):
- `.github/workflows/ci.yml`: `NODE_VERSION: "20"` → `"22"` (usado por los jobs frontend y e2e).
- `frontend/Dockerfile`: `FROM node:20-alpine` → `FROM node:22-alpine` (etapa de build de producción).
- `frontend/Dockerfile.dev` queda en Node 20: solo desarrollo, sin impacto en CI.

Verificado: YAML parsea (NODE_VERSION = 22); `npm ci --legacy-peer-deps` + `npm run test` en `node:22` (Linux) → 42 archivos, 456 pruebas pasan.
No verificado: `docker build -f frontend/Dockerfile` con node:22 (Docker Desktop no arrancó en esta sesión); la corrida real del CI en GitHub.

## 69. Lote 3 (PR-16): aviso cuando Datacrim no responde

Problema: con el ArcGIS del INEI caído, `fetch_crime_data` y `fetch_aggregated_by_dept` devolvían `total: 0`, igual que un año sin incidencias. La pantalla "Mapa del delito" mostraba un mapa vacío sin explicación.

Cambios:
- `backend/app/services/datacrim_service.py`: si el conteo es 0 y el cortacircuitos está activo, se lanza `SourceUnavailable` (antes se devolvía vacío). Un año sin registros con la fuente arriba sigue devolviendo vacío.
- `backend/app/routes/datacrim.py`: `/datacrim/heatmap` y `/datacrim/aggregated` convierten `SourceUnavailable` en HTTP 503 con detalle.
- `frontend/src/store/useDelitoStore.ts`: en 503 el error explica que la fuente no responde; el resto de errores tienen mensaje en español.
- `frontend/src/components/pages/DelitoUnificadoPage.tsx`: aviso `role="alert"` cuando hay error en el store.

Tests:
- `backend/tests/core/test_datacrim_resilience.py`: 2 casos nuevos (fuente caída lanza; cero genuino no es error). Módulo: 9 pasan.
- `frontend/src/components/pages/DelitoUnificadoPage.test.tsx`: aviso visible con error, ausente sin error.
- `frontend/src/store/useDelitoStore.test.ts`: mensaje de error actualizado y caso 503.

Verificado: `vitest run` completo → 42 archivos, 459 pruebas pasan; `npm run lint` → 0 errores (13 avisos previos); `tsc -b` → exit 0; `ruff` E9/F sobre los archivos tocados → limpio.

No verificado en esta sesión: suite completa de backend. Docker Desktop no está arriba, así que Postgres de pruebas (`localhost:5433`) no responde y 2 fallos + 5 errores son de conexión, no de código (271 pasan). Pendiente: correrla cuando Postgres esté arriba.

Pendiente del lote: el mensaje de error se muestra, pero el mapa conserva los últimos puntos cargados; no se limpian para no borrar el dato previo.

## 70. Lote 5 (parcial, código): PR-42, PR-27, PR-35, PR-36 (2026-12-20)

Sin archivos de producción en este cambio (compose, Dockerfiles, nginx, CI, `.env*`).

- **PR-42 (WebSocket):** `backend/app/core/ws_auth.py` consulta el usuario en BD (`_load_active_user`, en hilo aparte) y rechaza usuarios desactivados o inexistentes aunque el token sea válido. El rol se toma de la BD, no del claim. Pendiente: pasar el token de query string a otro mecanismo (requiere cambio en frontend y nginx; no se hizo).
- **PR-27 (validación de producción):** `backend/app/core/config.py`: el log ya no escribe la contraseña de la BD (antes la imprimía); JWT_SECRET < 32 caracteres y contraseñas por defecto (BD y ADMIN_PASSWORD) son errores de arranque en producción. `backend/app/core/auth.py`: la API key se compara con `hmac.compare_digest`. `backend/app/routes/auth.py`: `/auth/refresh` usa `get_jwt_secret()`; antes decodificaba con `settings.JWT_SECRET`, que vacío en desarrollo hacía fallar siempre el refresh.
- **PR-35 (adjuntos del COP):** `frontend/src/services/files.service.ts` descarga con `apiFetch` (token) y abre una URL de objeto local (`openFile`, `fetchBlob`). `FileUpload.tsx` ya no usa `<a href>` ni `<img src>` hacia `/api/files/*`; las miniaturas se cargan como blob y liberan su URL. Se eliminaron `downloadUrl` y `getThumbnailUrl`, que no tenían consumidores y generaban las URL sin token.
- **PR-36 (RSS):** `backend/app/services/ingestion_service.py` descarga cada feed con `requests.get(timeout=(5, 10))` antes de parsearlo; un feed caído no detiene a los demás.

Tests nuevos: `backend/tests/core/test_ws_auth.py` (4), `backend/tests/core/test_config_production.py` (6), `backend/tests/services/test_rss_timeout.py` (2). Actualizados: `frontend/src/services/files.service.test.ts`, `frontend/src/components/cop/FileUpload.test.tsx`.

Verificado: frontend `vitest run` → 459 pruebas pasan; `npm run lint` sin errores; `tsc -b` exit 0; ruff E9/F sobre los módulos tocados limpio; los tests nuevos de backend pasan (12).
No verificado: suite completa de backend. Docker Desktop sigue caído, así que Postgres de pruebas no responde y los tests que usan BD no corrieron en local. El cambio en `/auth/refresh` y en la API key toca rutas que sí usan BD: revisar en el CI.

Pendiente del lote 5, no tocado:
- PR-47 (índices `ix_*_id` duplicados): cambio de modelo y migración de Alembic; requiere decisión.
- PR-44 (dependencias con `>=`): fijar versiones cambia el build; requiere decisión.
- PR-33 (paginación), PR-43 (retención de datos personales): diseño, no parches.
- PR-08 (XSS en COP) y PR-26/PR-28/PR-08 headers: nginx, requieren OK por archivo.
- PR-39, PR-40, PR-41, PR-06, PR-09: archivos de producción (CI, compose, `.env*`), requieren OK por archivo.

## 71. Lote 5 (continuación, código): PR-08 (XSS en iconos COP) y PR-38 (backup y restore) (2026-12-20)

Sin archivos de producción en este cambio.

- **PR-08 (XSS en COP):** `frontend/src/components/cop/layerIcon.ts` (extraído de `LayerRenderer.tsx`): el icono de capa ya no interpola `style_config` en una cadena HTML. El color se valida como hex (si no, usa el valor por defecto), el tamaño se limita a 8–96 px y el emoji se escribe con `textContent`. La cabecera CSP de nginx (PR-08 en la parte de cabeceras) sigue pendiente porque es un archivo de producción.
- **PR-38 (backup y restore):** `scripts/backup.sh` y `scripts/restore.sh`:
  - `DB_CONTAINER` ejecuta `pg_dump`/`psql` dentro del contenedor con `docker exec`, sin necesidad de PostgreSQL en el host. La contraseña se pasa por nombre (`-e PGPASSWORD`), no en la línea de comandos.
  - `backup.sh`: si el volcado falla, se borra el archivo a medias (`trap ... ERR`).
  - `restore.sh`: sin terminal interactiva ni `RESTORE_CONFIRM=yes`, aborta en vez de quedarse esperando `read`.
  - Se corrigió `-mtime +${RETENTION_DAYS}` a `-mtime +"${RETENTION_DAYS}"`.

Tests nuevos: `frontend/src/components/cop/layerIcon.test.ts` (5 casos: HTML inyectado, color inválido, hex válido, tamaño fuera de rango, emoji como texto).

Verificado: `bash -n` en ambos scripts; con un `pg_dump` falso que falla, no queda archivo; `restore.sh` sin confirmación aborta con mensaje.
No verificado: backup y restore contra una base real (Docker caído en esta sesión; "restauración nunca probada" de PR-38 sigue abierto hasta hacerlo).

## 72. nginx del frontend: cabeceras, exposición y caché (PR-08, PR-26, PR-28) (aprobado por el usuario)

Archivo de producción: `frontend/nginx.conf` (aprobado por el usuario).

- **PR-08 (cabeceras):** `X-Frame-Options SAMEORIGIN`, `X-Content-Type-Options nosniff`, `Referrer-Policy strict-origin-when-cross-origin`, `Content-Security-Policy` (`script-src 'self'`; `'unsafe-inline'` en estilos por Leaflet/Tailwind; orígenes de fuentes y de tiles listados). `server_tokens off`. HSTS no se añadió: el servicio sirve HTTP; debe añadirse detrás de TLS.
- **PR-28 (exposición):** `/api/metrics` y `/uploads/` responden 404 desde nginx. Los adjuntos se descargan con token por `/api/files/{id}/download`. El backend mantiene `/uploads` internamente.
- **PR-26 (caché y log):** `/assets/` con `Cache-Control: public, max-age=31536000, immutable`; `/ws` sin `access_log` porque el token va en la query string (PR-42, pendiente de cambiar a otro mecanismo).

Verificado con `nginx:1.27-alpine` y un backend simulado (`--add-host backend:127.0.0.1`):
- `nginx -t` → sintaxis correcta.
- `/` lleva las cabeceras de seguridad y CSP.
- `/assets/app.js` → una sola `Cache-Control` con `max-age` e `immutable`.
- `/assets/inexistente.js`, `/api/metrics` y `/uploads/x` → 404.

Limitaciones:
- Un `add_header` dentro de `location` reemplaza las cabeceras del servidor. `/assets/` solo lleva `nosniff`, sin CSP ni `X-Frame-Options`. Es aceptable para JS estático, pero hay que saberlo.
- No verificado: el WebSocket a través de nginx con el stack completo, y la carga de mapas con la CSP activa en navegador. Revisar en la app levantada.

## 73. PR-23: `/health/ready` responde 503 cuando no está listo (2026-12-21)

Sin archivos de producción en este cambio.

- `backend/app/routes/health.py`: `/health/ready` responde 503 si PostgreSQL o Redis fallan (antes siempre 200, así que un balanceador o un healthcheck nunca lo veía caído). El cuerpo ya no incluye el detalle del error (host, puerto, mensaje); queda en el log del servidor.
- `backend/tests/routes/test_health.py`: `test_health_ready` ahora exige que el código HTTP coincida con el estado; se añaden casos de 503 (base caída, sin fuga de host) y 200. Se quita un `import pytest` sin uso.

Pendiente de este mismo ítem (archivo de producción, requiere OK): el healthcheck del `backend/Dockerfile` y el del compose siguen usando `/health`, que siempre responde 200; deben apuntar a `/health/ready`.

Verificado: suite completa de backend con Postgres y Redis arriba → 292 pasan, 19 omitidos (opt-in), 0 fallos. ruff E9/F limpio en los archivos tocados.

## 74. compose: fase A de PR-06 y PR-40 (aprobado por el usuario, 2026-12-21)

Archivos de producción: `docker-compose.yml` (aprobado); `docker-compose.override.yml` (solo desarrollo, aprobado).

- **Exposición (PR-06):** db, redis y kafka publican solo en `127.0.0.1`. Zookeeper ya no publica el 2181. Kafka deja de publicar el 9093 (lo usa el backend por la red interna). Backend en `127.0.0.1:8001`. Frontend sigue en `0.0.0.0:3000`, que es la entrada pública a propósito.
- **Desarrollo (override):** db, redis, kafka y backend también publican en `[::1]`. Sin esto, en Windows `localhost` se resuelve primero a IPv6 y cada conexión tardaba ~2 s. Medido: con el override, `localhost:8001` y `localhost:5433` responden en 1–2 ms.
- **Imagen (PR-40):** `postgres:15` → `pgvector/pgvector:pg15`. Misma versión (PostgreSQL 15.20) y mismo glibc; el volumen existente funciona y `vector` está disponible.
- **Healthcheck (PR-23):** backend usa `/health/ready`.
- **Reinicio:** `restart: unless-stopped` en redis, zookeeper, kafka, backend y frontend.

Pendiente de PR-06 (fase B, necesita `ci.yml` y `.env.example`): contraseñas de BD y Redis obligatorias, Redis con `requirepass`, y Kafka con autenticación en vez de PLAINTEXT.

Verificado con el stack levantado:
- `docker compose config` valida; puertos publicados como se indica.
- backend `healthy`; `/health/ready` 200 con base y Redis ok; `/health/live` 200.
- `osint_db` conserva sus 32 tablas.
- suite completa de backend contra `osint_db_test` por el puerto 5433 nuevo: 292 pasan, 19 omitidos (opt-in), 0 fallos.

## 75. compose: fase B1 de PR-06, contraseñas obligatorias (aprobado por el usuario)

Archivos: `docker-compose.yml`, `.github/workflows/ci.yml` (job integration-test), `.env.example`, `run.sh` (todos aprobados).

- `DB_PASSWORD` y `REDIS_PASSWORD` son obligatorias en compose (`${VAR:?...}`). Sin valor por defecto: compose falla si faltan.
- Redis exige clave (`--requirepass`). Su healthcheck la usa (`redis-cli -a`). El backend recibe `REDIS_URL` con clave por la variable de entorno de compose, que tiene prioridad sobre `env_file`.
- `run.sh` crea el `.env` raíz si falta, con `DB_PASSWORD=osint` (mantiene el volumen actual; solo local) y `REDIS_PASSWORD` aleatoria. Pasa `REDIS_URL` con clave al uvicorn local y usa la clave en la comprobación de Redis.
- CI: el job `integration-test` define `DB_PASSWORD` y `REDIS_PASSWORD` de un solo uso (`ci-only-<run_id>`).

Pendiente de PR-06 (fase B2): Kafka con autenticación SASL. Requiere cambios en productor, consumidores y JAAS del broker.

Nota: `backend/.env` (protegido, no tocado) sigue con `REDIS_URL` sin clave. El arranque por `run.sh` lo sobrescribe; arrancar uvicorn a mano con ese archivo fallará con NOAUTH.

Verificado: `docker compose config` valida; sin `DB_PASSWORD` falla con el mensaje esperado; Redis rechaza sin clave y responde PONG con ella; backend `healthy`; `/health/ready` 200 con base y Redis ok; `osint_db` conserva 32 tablas; suite de backend 292 pasan, 19 omitidas, 0 fallos (con REDIS_URL autenticada).

## 76. backend/Dockerfile: usuario sin privilegios y healthcheck a /health/ready (PR-21, aprobado por el usuario)

- Usuario `app` (uid/gid 10001). La imagen corre como `app` con `HOME=/home/app`.
- Solo escribibles: `/uploads` (`UPLOAD_DIR` en compose), `/app/uploads` (valor por defecto) y `/app/app/data` (modelo del clasificador, `POST /ml/train`). `/app` no es escribible.
- Healthcheck: `/health/ready` (antes `/health`, PR-23).
- El usuario se crea después de instalar dependencias, para no invalidar esas capas de caché.

Pendiente: imagen no multi-stage (aún lleva gcc y herramientas de compilación). El volumen `uploads_data` existente en equipos previos quedó con dueño root: hay que cambiarle el dueño a 10001 antes de recrear el backend, o las subidas fallarán.

Verificado en la imagen construida (`osint-backend:prodcheck`): `id` = app (10001); escritura permitida en las tres rutas; `/app` no escribible; `import app.main` correcto con variables de desarrollo; `docker compose config` sin cambios.

Despliegue en el stack local (aprobado):
- Volumen `osint-intel_uploads_data`: dueño cambiado de root (0:0) a 10001:10001.
- `docker compose up -d --build backend`: osint_backend healthy; proceso `app` (10001); escritura correcta en /uploads y /app/app/data; `/health/ready` 200 con base y Redis ok; `/health/live` 200.
- No se probó una subida real por API (requiere autenticación); la escritura en disco sí.

## 77. ci.yml: PR-39, quitar continue-on-error de E2E y publicación (aprobado por el usuario)

- `frontend-e2e` (Playwright) y `cd-publish-images` (GHCR) dejan de ser opcionales. Ambos han pasado en los últimos runs de main.
- Se mantienen con `continue-on-error` por razones documentadas: `mypy` (216 errores, PR-19); `pip-audit` y `npm audit` (vulnerabilidades pendientes de triage, RSK-010); pasos de Alembic (migración baseline incompleta, RSK-006).
- Comentarios de justificación actualizados para no citar la condición de "primera vez en CI".
- Verificado: `ci.yml` conserva CRLF y 8 jobs; los dos jobs cambiados ya no tienen el flag. El efecto real se verá en el próximo run de CI.

## 78. Lote 6 de la re-revisión de salida a producción (PR-48, PR-49, PR-50, PR-29, PR-54, PR-61, restos de PR-16 y PR-15)

Estado de cada hallazgo y su verificación: `22_PRODUCTION_READINESS.md`, sección 3, "Avance del Lote 6".

- **PR-48** (`core/source_cache.py`): la clave de `source_cached` incluye `módulo.función`. Frontend: `useDelitoStore.fetchYears` descarta valores que no sean números.
- **PR-49** (`routes/sutran.py`, `services/sutran_service.py`): `/sutran/rutas-alternas` requiere autenticación, lista solo nombres de región o devuelve el GeoJSON de una región (404 si no existe), serializado fuera del loop. Se eliminó `fetch_regiones_rutas`. Redis: `--maxmemory ${REDIS_MAXMEMORY:-256mb}` y `--maxmemory-policy volatile-lru` en `docker-compose.yml`, aprobado por el usuario y aplicado (contenedor recreado; `CONFIG GET maxmemory` = 268435456).
- **PR-50** (`services/websocket_manager.py`, `main.py`): `bind_loop` en el lifespan; `broadcast_sync` usa `run_coroutine_threadsafe` desde hilos.
- **PR-29** (`services/rag_service.py`): incidentes desde `cop_incidents`; un fallo de esa consulta ya no tumba `/ai/query`.
- **PR-54** (`core/rate_limiter.py`, `store/useAuthStore.ts`): cupo por usuario autenticado, sondas de salud sin límite; el front solo cierra sesión con 401/403.
- **PR-61** (`routes/files.py`, `events.py`, `alerts.py`): 422 con id no UUID, 404 con evento o alerta inexistente.
- **PR-16** (`services/datacrim_service.py`, `routes/datacrim.py`): cortacircuitos en todos los helpers de ArcGIS; rutas en 503 ante caída; `update-info` degrada con `arcgis.available: false`.
- **PR-15** (`services/cop_service.py`, `components/cop/LayerRenderer.tsx`, nuevo `layerFeatures.ts`): semilla y filas antiguas de `vias_sutran` y `noticias` corregidas; puntos en capas de líneas se dibujan como círculos; `geometry` inválido tolerado.
- Tests nuevos: `test_sutran_rutas_alternas.py`, `test_ai_query.py`, `test_rate_limit_subject.py`, `test_cop_legacy_layers.py`, `layerFeatures.test.ts`, y casos añadidos en `test_source_cache.py`, `test_websocket_manager.py`, `test_datacrim_resilience.py`, `test_files.py`, `test_events.py`, `test_alerts.py`, `useAuthStore.test.ts`, `useDelitoStore.test.ts`.
- Verificado: pytest 326 passed / 19 skipped; `ruff check app/` limpio; vitest 476/476; `tsc -b` y build exit 0; eslint 0 errores. Comprobación en vivo contra el backend (reiniciado para cargar el código, porque `--reload` dejó de detectar cambios en el montaje de Windows).
- No verificado: recorrido en navegador de `/mapadelito` con sesión iniciada; eventos WebSocket con una conexión real; smoke completo de las 96 rutas.

## 79. Lote 7 (en curso): PR-27, validate_production

- `core/config.py`: normalización de `ENV`; entornos no productivos explícitos (development, dev, local, test, testing); CORS con `*` en cualquier posición; contraseñas numéricas comunes; `REDIS_URL` sin contraseña y `JWT_EXPIRATION_HOURS` > 24 se rechazan en producción.
- Tests: `tests/core/test_config_production.py` (+10 casos). Suite backend: 336 passed, 19 skipped; ruff limpio.
- PR-55 (`schemas/user.py`): política mínima de contraseñas en alta, edición y cambio.
- PR-56 (`core/rate_limiter.py`): bloqueo de login con ventana desde el primer fallo.
- PR-10 (`core/auth.py`, `routes/auth.py`): tokens con huella del hash de contraseña; cambiar la contraseña revoca los anteriores.
- Tests del lote: 348 passed, 19 skipped. Nota: los contadores de rate limit de Redis db 15 se acumulan entre ejecuciones de la suite; limpiar `rl:*` y `rlf:*` si aparecen 429 inesperados.
- PR-57 (backend) y PR-68 (`routes/*.py`, `main.py`, `files.py`): rutas de datos y `/ai` con sesión; `/uploads` ya no se sirve; subir archivos y `/ai` exigen analyst. Tests: `tests/routes/test_public_surface.py`. Verificado en vivo (401 sin token, `/uploads` 404).
- PR-57 (nginx, aprobado por el usuario): `frontend/nginx.conf` devuelve 404 en `/api/docs`, `/api/redoc` y `/api/openapi.json`. Verificado con una instancia temporal de nginx 1.27 (sintaxis OK y los 4 paths en 404).
- PR-51 (`core/config.py`, `routes/auth.py`): registro público desactivado por defecto (`PUBLIC_REGISTRATION_ENABLED=false`). Decisión del usuario. Verificado en vivo: 403.
- PR-09 (`backend/.env.example`, `run.sh`, `frontend/src/components/pages/LoginPage.test.tsx`): sin contraseña por defecto en versionado; `run.sh` genera una aleatoria al crear `backend/.env`. `backend/.env` rotado con OK del usuario: contraseña nueva generada sin registrarla, `ADMIN_PASSWORD` actualizado y backend recreado con `docker compose up -d backend` (un `docker restart` no vuelve a leer `env_file`). Verificado: login admin 200 con la nueva y 401 con una incorrecta.
- Lote 7 completo.
- Tests del lote: 362 passed, 19 skipped.
- Tests del lote: 361 passed, 19 skipped.

## 80. Lote 8 (en curso): PR-52, logs sin token

- `backend/app/core/logging_config.py`: `RedactTokenFilter` sobre `uvicorn.access` y `uvicorn.error`; oculta `token=` en la query string. Tests nuevos: `tests/core/test_log_redaction.py` (3 casos en verde; ruff limpio).
- `frontend/nginx.conf` (aprobado por el usuario): formato de log sin query string; `/ws` y `/c2/ws` con coincidencia exacta y `access_log off`; resolver de Docker (PR-58); cabeceras y caché de `index.html` (PR-65); rutas `/tmp` para la imagen sin root (PR-59, pendiente).
- Verificado: `nginx -t` con nginx 1.27-alpine OK. Instancia temporal en `osint-intel_osint_network`: `/api/health/live` 200; handshake de `/ws` y `/c2/ws` llega al backend (403 con token inválido); 0 líneas con `token=` en el log de nginx.
- No verificado: conexión WebSocket real con sesión válida a través del frontend de producción.
- Pendiente del Lote 8: PR-53 (decisión TLS), PR-06 (decisión Kafka SASL y `docker-compose.prod.yml`), PR-59, PR-21, PR-60, PR-11, PR-38, PR-37.

## 81. Lote 9 (en curso): PR-62, PR-64, PR-70

- PR-62 (`core/kafka_consumer.py`, `services/streaming/{nlp,event,risk}_consumer.py`): el deserializador devuelve `InvalidMessage` en lugar de lanzar; los tres bucles descartan el mensaje con un log de error y siguen. Antes, un JSON inválido provocaba reconexión en el mismo offset sin fin. Tests: `tests/core/test_kafka_invalid_message.py` (6).
- PR-64 (`routes/health.py`): el cliente de Redis y el `KafkaAdminClient` se reutilizan entre llamadas a `/health`; se recrean solo tras un fallo. Tests: `tests/routes/test_health_clients.py` (4). No se cambió la cubeta del rate limit de `/health`.
- PR-70 (`core/auth.py`, `core/rate_limiter.py`): `get_current_user` pasa a `def` (FastAPI la ejecuta en el pool de hilos) y la consulta a Redis del middleware corre con `run_in_threadpool`.
- Verificado: suite backend completa 375 passed, 19 skipped (antes de este lote, 362 passed, 19 skipped, más los 13 tests nuevos); `ruff check app/` limpio.
- Pendiente de Lote 9: PR-63 (los GET persisten en BD) requiere decidir si la persistencia pasa a la ingesta programada; PR-33 (paginación) requiere cambio coordinado con el frontend; el resto del lote sigue en `22_PRODUCTION_READINESS.md`.
- PR-41 (`backend/.env.example`): todas las variables de `config.py` documentadas; las opcionales como líneas comentadas con su valor por defecto (no cambian el arranque). `REDIS_URL` ahora muestra el formato con contraseña; el job de integración no se ve afectado porque compose sobrescribe `REDIS_URL`.
- PR-69 (`routes/bomberos.py`): `/bomberos/incidents/{id}` inexistente responde 404 (antes 200 con `error`). El frontend solo usa el listado. Test: `tests/routes/test_bomberos_incident.py`.
- Pendiente de PR-69: `RATE_LIMIT_ENABLED` no tiene efecto; requiere decidir si se hace efectivo (y se prohíbe en producción) o se elimina.
- PR-69 (frontend): eliminados `services/datacrim.service.ts` y su test; no tenían usos y llamaban a `/datacrim/stats`, que no existe. Verificado: tsc OK; vitest 472/472; eslint 0 errores (13 advertencias preexistentes).

## 82. Lote 9 (segunda aprobación): PR-69, PR-36, PR-43

- PR-69 (`core/rate_limiter.py`, `core/config.py`): `RATE_LIMIT_ENABLED` ahora tiene efecto en el middleware y `validate_production()` rechaza `false`. `tests/conftest.py` fija `false`: los tests de cupo (`test_rate_limit_subject.py`) lo activan con fixture y el de configuración de producción lo fija en `True`.
- PR-36 (`services/ingestion_service.py`): verificado a mano: solo `rpp.pe/rss` devuelve XML; `elcomercio`/`gestion` redirigen a HTML y los otros dan 404 o 403. Se dejan solo los que funcionan (11 de 12 rotos, no 10 como decía el informe).
- PR-43 (`services/retention_service.py`, `core/config.py`, `main.py`): purga por lotes de `audit_logs` (365 días) y `raw_items` (90 días). Desactivada por defecto (`RETENTION_ENABLED=false`); job en el scheduler cada `RETENTION_INTERVAL_HOURS`. Tests: `tests/services/test_retention.py` (3). Pendiente de decisión legal (PW-S02) antes de activarla en producción.
- Pendiente de Lote 9: PR-63 (persistencia en GET de seis rutas: bomberos, cnat, militares, noticias, sismos, sutran) y PR-32 (worker separado, con cambio de `docker-compose.yml` que requiere OK).

## 83. Lote 9 (segunda aprobación): PR-63, persistencia fuera de los GET

- `services/external_persistence.py` (nuevo): `sync_<fuente>` para bomberos, cnat, militares, noticias, sismos y sutran, con la misma lógica de mapeo y las mismas claves de caché que tenían los GET. `sync_external_sources()` corre cada fuente con su propia sesión; un fallo no afecta a las demás.
- `routes/{bomberos,cnat,militares,noticias,sismos,sutran}.py`: se quitó el bloque de escritura. Los GET ya no escriben; el fallback a la base de datos se mantiene.
- `main.py`: el job `external_persistence` se registra en el scheduler de la ingesta (cada `INGESTION_INTERVAL_MINUTES`). Consecuencia: si `INGESTION_ENABLED=false`, el fallback de los GET no tendrá datos guardados.
- Tests: `tests/services/test_external_persistence.py` (5): el GET de militares no escribe; el job persiste; no reescribe datos sin cambios; un error de BD revierte sin propagar; un fallo de fuente no detiene a las demás.
- Verificado: suite backend 386 passed, 19 skipped; `ruff check app/` limpio.
- Pendiente de Lote 9: PR-32 (worker separado, requiere OK para `docker-compose.yml`).

## 84. Lote 9 (tercera aprobación): PR-32, worker separado (código; compose pendiente de OK)

- `core/config.py`: `RUN_BACKGROUND_JOBS` (por defecto true: todo en la API, como antes), `WS_RELAY_PUBLISH` y `WS_RELAY_SUBSCRIBE` (por defecto false), `WS_RELAY_CHANNEL`.
- `services/background_jobs.py` (nuevo): pipeline Kafka y scheduler, código movido desde el lifespan de `main.py` sin cambios de lógica.
- `app/worker.py` (nuevo): proceso sin HTTP con `python -m app.worker`; se detiene limpiamente con SIGTERM/SIGINT.
- `services/websocket_manager.py`: relay por Redis pub/sub. El worker publica (`WS_RELAY_PUBLISH`) y la API suscrita difunde a sus clientes (`WS_RELAY_SUBSCRIBE`). Sin estas banderas el comportamiento es el mismo.
- Tests: `tests/services/test_worker_relay.py` (4). Suite backend 390 passed, 19 skipped; ruff limpio.
- Aplicado el diff de `docker-compose.yml` (servicio `worker` y dos variables en `backend`), con OK del usuario. Verificado en contenedores: el worker une sus tres grupos de Kafka y el scheduler queda desactivado; el relay funciona en ambos sentidos: un evento publicado desde el worker llega a un WebSocket conectado a la API. Pendiente: el worker hereda el HEALTHCHECK de la imagen (consulta `:8000`), así que aparece `unhealthy`.

## 85. Lote 9: PR-47, índices redundantes

- Verificado en `osint_db` (solo lectura): 4 índices `ix_*_id` duplican la clave primaria y 6 índices de una columna quedan cubiertos por un índice compuesto o por la restricción única `uq_external_source_id`.
- `migrations/versions/b3e9d4a7c210_drop_redundant_indexes.py` (nueva, tras `fd8e2c1a4b5f`): elimina los 10 índices; `downgrade` los recrea.
- Modelos: se quita `index=True` en las 10 columnas (`cop.py`, `event.py`, `user.py`, `raw_item.py`, `external_event.py`).
- Verificado en `osint_db_test` (reiniciado solo en esa base): `upgrade head`, `alembic check` sin diferencias, `downgrade -1`, `upgrade head` de nuevo. Suite backend 390 passed, 19 skipped; ruff limpio.
- **No aplicado en `osint_db`.** Esa base no tiene `alembic_version` (PR-37): antes hay que hacer el `stamp head` con respaldo. Sin ese paso, `upgrade head` intentaría recrear tablas existentes.
- Quedan fuera de este cambio: los índices de PK de las tablas `c2_*` (no existen en `osint_db`; hay que revisarlos cuando se creen) y el resto de PR-47 (Google Fonts y `recharts` sin uso, que son cambios de frontend).

## 86. Lote 9: PR-33, paginación opcional (backend)

- `core/pagination.py` (nuevo): `limit` (1–5000) y `skip` opcionales, y el helper `paginate`.
- `/militares/`, `/sismos/reportes` y `/mapa/marcadores` aceptan `limit` y `skip`. Sin `limit` la respuesta es la de siempre. En el mapa, `total` y `conteo` siguen calculados sobre todo el resultado filtrado; solo se recorta la lista `marcadores`.
- Limitación: el recorte es después de consultar las fuentes. Reduce el tamaño de la respuesta, no el trabajo de las fuentes externas.
- Pendiente (coordinado con frontend): que las pantallas usen `limit`/`skip`.
- Tests: `tests/routes/test_pagination.py` (9). Suite backend 399 passed, 19 skipped, con Redis temporal sin contraseña igual que CI; ruff limpio.

## 87. Lote 9: PR-33, frontend de militares

- `MilitaresPage.tsx`: pide la lista con `limit` (50 por página). El botón "Cargar más" sube el límite en 50 y vuelve a pedir; aparece mientras la última respuesta llena la página. El contador muestra "N+" cuando hay más.
- No se paginó `SismosCnatUnificadoPage` ni el mapa de marcadores: pintan todos los puntos en el mapa y recortarlos ocultaría datos sin aviso. Queda como decisión de producto.
- Verificado: tsc OK; vitest 473/473 (test nuevo de límite y "Cargar más"); eslint 0 errores (2 avisos previos en el archivo); build OK.

## 88. Verificación del Lote 7 (PR-51, PR-09)

- PR-51: registro público desactivado por defecto; `POST /auth/register` en el backend en vivo responde 403. Sin cambios de código.
- PR-09: `.env.example` con `ADMIN_PASSWORD` vacío, `run.sh` genera una aleatoria; contraseña viva rotada antes. Sin cambios de código.
- `22_PRODUCTION_READINESS.md` actualizado: ambos cerrados.

## 89. Lote 9: PR-47, frontend

- Se elimina la dependencia `recharts` de `frontend/package.json` y del lockfile. Ningún archivo de `src` la importaba.
- Verificado: tsc OK; vitest 473/473; build OK; eslint 0 errores (13 avisos previos).
- Pendiente de decisión: la fuente Inter de Google Fonts en `index.html`. Quitarla cambia la tipografía de toda la app.

## 90. Lote 8: PR-37, stamp de Alembic en osint_db

- Respaldo previo: `osint-intel-backups/osint_db_pre_PR37_20261222_154826.dump` (fuera del repositorio; formato custom, 747 KB).
- Restauración de prueba en una base temporal (`osint_restore_check`, eliminada después): 32 tablas y conteos iguales en `users`, `events`, `cop_incidents`, `raw_items` y `external_events`.
- `alembic stamp fd8e2c1a4b5f` en `osint_db`. Se usa la revisión anterior a PR-47, no `head`: con `head` la base quedaría marcada como si tuviera la migración de índices, que todavía no está aplicada.
- Comparación modelos vs base (solo lectura): 10 diferencias, todas `remove_index`, es decir, exactamente los índices que elimina `b3e9d4a7c210`. El resto coincide.
- Pendiente: `alembic upgrade head` en `osint_db` (PR-47), con OK aparte.

## 91. Lote 9: PR-47, migracion aplicada en osint_db

- Respaldo previo: `osint-intel-backups/osint_db_pre_PR47_20261222_161315.dump` (fuera del repositorio), verificado con pg_restore -l.
- `alembic upgrade head` en osint_db: fd8e2c1a4b5f -> b3e9d4a7c210. `alembic current` = b3e9d4a7c210 (head); `alembic check` sin diferencias.
- Verificado en la base real: los 10 indices eliminados ya no existen; users, raw_items y external_events conservan sus conteos; users_pkey intacto. Backend /health/ready 200.

## 92. Separación de modos de compose

- `docker-compose.override.yml` renombrado a `docker-compose.dev.yml` (git mv). Ya no se carga automáticamente: `docker compose up` levanta la configuración de producción.
- Desarrollo: `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d`. Lo usan `run.sh` (infraestructura) y el README (paso 2).
- Validado: `config -q` de la base y de base+dev; sintaxis de `run.sh`.
- Sin reiniciar contenedores. El frontend en marcha es la imagen de producción; el backend sigue con la configuración de desarrollo hasta recrearlo.

## 93. Backend y worker en modo produccion (sin override)

- `docker compose -f docker-compose.yml up -d --build backend worker`. Backend: imagen de produccion, sin --reload ni codigo montado, `/health/ready` 200, sin errores en el log.
- Compose recreo db, redis y kafka porque sus puertos cambian entre base y dev. Kafka se reinicio a las 22:09:15; el worker tuvo un rebalanceo breve y despues sus tres grupos quedaron Stable con 1 miembro cada uno.
- Relay verificado contra el backend de produccion: un evento publicado desde el worker llega a un WebSocket conectado a la API.
- Pendiente: ENV sigue en development (viene de backend/.env), asi que validate_production() no se ejecuta en esta prueba local. El perfil de produccion real (PR-06) debe fijar ENV=production.
- Worker sigue unhealthy por el healthcheck heredado (pendiente de OK para docker-compose.yml).

## 94. Decisiones del usuario sobre el Lote 9 y Lote 8

- PR-53 (TLS): opción B. TLS en el nginx del frontend con HSTS. Pendiente: dominio y certificados (no disponibles aún).
- PR-06 (Kafka): opción A. PLAINTEXT aceptado; el perfil de produccion no publica Kafka. Pendiente: docker-compose.prod.yml con OK por archivo.
- PR-43 (retencion): opcion A. RETENTION_ENABLED se mantiene en false hasta la revision legal (PW-S02). Riesgo aceptado.
- PR-67 (tokens): opcion A. Tokens en localStorage con CSP como mitigacion. Riesgo aceptado; migracion a cookies queda como tarea aparte.
- PR-33 sismos y mapa: opcion A. Sin paginacion por ahora. Riesgo aceptado.
- DB_PASSWORD: opcion B. Se mantiene osint: el usuario confirma que esta maquina no es produccion. Riesgo aceptado para este entorno; el despliegue real debe usar otra contrasena.
- PR-44 y PR-66: pendientes de OK por archivo.
- Worker healthcheck: opcion B (heartbeat propio). Pendiente: codigo y diff de compose con OK.
- Fuente Inter: opcion A (autoalojada con @fontsource).
- Dependencias (PR-44, PR-66): opcion A (versiones exactas y acciones con SHA).

## 95. Ejecucion de decisiones 7, 8 y 9

- Decision 7 (Inter): fuente autoalojada con @fontsource/inter; Google Fonts quitado de index.html. Build sin referencias a Google; 42 archivos woff2 servidos. Pendiente aparte: la CSP de frontend/nginx.conf aun permite fonts.googleapis (archivo de produccion, con OK).
- Decision 8 (healthcheck worker): latido en archivo cada 15 s (app/worker.py), comando "healthcheck" y tests (5). Pendiente OK: bloque healthcheck en docker-compose.yml.
- Decision 9 (dependencias): requirements.txt fijado con versiones exactas (45). SQLAlchemy fijado en 2.0.59 porque el requirement original es <2.1 y el entorno tenia 2.1.10 (fuera de rango). Verificado: suite 404 passed, 19 skipped; alembic check limpio; pip check sin conflictos.
- Pendiente OK por archivo (diffs preparados en osint-intel-backups/pendientes_OK): ci.yml (22 referencias de acciones a SHA), backend/Dockerfile (torch==2.16.0), docker-compose.yml (healthcheck del worker).

## 96. Healthcheck del worker aplicado

- docker-compose.yml: healthcheck del worker con `python -m app.worker healthcheck` (aprobado por el usuario). Reconstruido y recreado solo el worker.
- Verificado: estado healthy; comando manual rc 0; grupos Kafka nlp, event y risk Stable.
- Pendiente de OK: ci.yml (SHA de acciones) y backend/Dockerfile (torch==2.16.0).

## 97. Pines de CI y torch aplicados

- .github/workflows/ci.yml: 22 referencias a acciones fijadas a SHA (tag en comentario). Verificado: YAML valido, 8 jobs, 0 referencias por tag.
- backend/Dockerfile: torch==2.16.0 (la version del entorno local). Verificado solo por lectura; la imagen se construye en el job Docker - Build Images de CI, no localmente.
- Lint: CI ejecuta ruff solo sobre app/ (pasa). Hay 24 avisos previos en tests/ fuera de la compuerta de CI; no se tocaron.
- PR-44 y PR-66 quedan cerrados en lo accionable.

## 98. Decisiones de cierre de pendientes

- PR-53 (TLS): el usuario indica que todo corre en red interna y local. TLS queda diferido; la opcion 1-B anterior queda superada. Riesgo aceptado para red interna; reabrir si se expone fuera de la red.
- Entorno: el usuario confirma que esta maquina es solo de desarrollo. DB_PASSWORD=osint se mantiene como riesgo aceptado para este entorno (confirmado; la seccion 94 queda vigente).
- Cache de digests en Redis (TTL 24 h): riesgo aceptado. Si se vacia la base, borrar las claves de digest en Redis para forzar la reescritura.
- Perfil de produccion (PR-06): docker-compose.prod.yml fija ENV=production en backend y worker, exige CORS_ORIGINS y no publica Kafka. Validado con docker compose config. Pendiente de aplicar (OK del usuario).
- CSP de frontend/nginx.conf: se quita fonts.googleapis y fonts.gstatic de style-src y font-src (ambos bloques). Pendiente de aplicar (OK del usuario).

- Aplicado (OK del usuario): docker-compose.prod.yml (nuevo) y frontend/nginx.conf (CSP sin Google Fonts). Verificado: docker compose config con el perfil (rc 0; sin CORS_ORIGINS falla); nginx -t con la imagen nginx-unprivileged 1.30 (syntax ok). Sin reconstruir ni desplegar; el perfil de produccion no se ha levantado porque la validacion exige valores de produccion.

## 99. PW-R06: verificación de seguridad y PR-57

- Verificado en código: PR-27 (normalización de ENV, validación fail-closed, tests), PR-68 (escrituras con require_write_role), PR-51 (registro 403 por defecto), PR-10 (refresh no admitido como access en HTTP y WebSocket; revocación abierta).
- PR-09: el árbol actual no tiene valor por defecto. El historial contiene un valor débil conocido en backend/.env.example (commit c0a47c1). Secreto expuesto: rotar cualquier entorno que lo haya usado. No se reescribe el historial sin aprobación.
- PR-55: mínimo de 10 caracteres; sin reglas de complejidad. PR-56: lockout con ventana fija de 15 min; aceptado.
- PR-57 (corregido): docs, redoc y openapi.json solo fuera de producción. docs_enabled() en app/core/config.py, cerrado por defecto para entornos desconocidos. Tests en tests/core/test_docs_exposure.py.
- Verificado: suite completa 416 passed, 19 skipped (Redis temporal sin contraseña, como CI); ruff app/ limpio; /docs responde 200 en desarrollo.
- Pendiente: PR-10 revocación (requiere almacén de revocación); rotación de la contraseña expuesta.

## 100. PW-R07: revision y cabeceras de /assets (PR-65)

- Verificado en codigo: PR-52, PR-58, PR-59, PR-11, PR-21, PR-38, PR-60 y PR-39 cerrados o con excepcion documentada (mypy no bloqueante; pip-audit no bloqueante por CVE de Pillow sin correccion).
- PR-65 (corregido, OK del usuario): frontend/nginx.conf, bloque location /assets/ con X-Frame-Options, Referrer-Policy, Permissions-Policy y Content-Security-Policy, iguales a las del servidor. Verificado: nginx -t con la imagen nginx-unprivileged 1.30 (successful). Pendiente de verificar en contenedor de produccion (las cabeceras solo se ven con la imagen de produccion).
- Pendiente: PR-60 subred fija 172.28.0.0/16 (requiere ventana de mantenimiento).

## 101. PW-R08: revision del bloque de rendimiento y resto

- Verificado en codigo (lectura, sin mediciones nuevas): PR-62, PR-64, PR-69, PR-70, PR-41 y PR-33 ya estan corregidos o no aplican tal como describe el informe.
- PR-70: el rate limiter corre con run_in_threadpool y get_current_user es sincrona (FastAPI la ejecuta fuera del event loop).
- PR-41: docker-compose.yml pasa backend/.env al backend (env_file). REDIS_URL del ejemplo ya incluye contrasena.
- Abiertos: PR-36 (feeds RSS rotos, dependen de fuentes externas) y PR-41 documentacion (21 variables de config.py). PR-64: /health/ready sin Kafka, decision de diseno a confirmar.
- Backlog: PW-R08 actualizado a En progreso con este detalle.

## 102. PW-I04: decision de bootstrap del esquema

- Verificado: job backend-migration-test en ci.yml sin continue-on-error; pasa en las ultimas 6 ejecuciones de main (upgrade head sobre Postgres vacio, check, downgrade base y upgrade head).
- Decision (usuario, 2026-12-23): create_all() sigue siendo la fuente de verdad del esquema al arrancar; Alembic gestiona cambios incrementales post-bootstrap.
- Consecuencia: el SQL 001_add_audit_and_hash_columns.sql no se integra en la cadena de Alembic.
- PW-I04 pasa a Cerrado en 20_PENDING_WORK.md.

## 103. Bloque de tests: medicion de PW-T01 y PW-T02

- Cobertura frontend (vitest, 2026-12-24): lineas 66,7% global; media 40,6% en 30 archivos criticos (LoginPage 91%, CopPage 73%, DelitoUnificadoPage 100%). Brecha: components/cop/ en 0%.
- No existe componente Dashboard; la ruta / redirige a /mapadelito.
- E2E: 15 pasan en local (tras instalar Chromium de Playwright); 45/45 en 3 repeticiones.
- Pendiente: PW-T03 (Locust) no existe; PW-T01 decidir umbral de cobertura en CI y tests de COP.

## 104. PW-T03: escenario de carga con Locust

- Creado backend/loadtest/locustfile.py (LectorOsint: /events, /auth/me y /health/live; un login por ejecucion) y backend/loadtest/README.md.
- Excluidos: POST /raw-items/ingest-stream y /raw-items/ingest-real (Kafka y scraping externo); GET /dashboard/resumen (fuentes externas). El criterio "/raw-items/ingest" del backlog no existe como ruta.
- locust 2.48 en requirements-dev.txt (no en produccion). backend/loadtest/resultados/ ignorado en .gitignore.
- Lint: ruff limpio. Smoke: no ejecutado: Docker Desktop apagado (backend en 8001 sin respuesta).
- Pendiente: ejecutar 10/50/100 usuarios con el stack arriba; resultados y punto de saturacion.

## 105. PW-T03: resultados de Locust (rate limit activo)

- Smoke 5 usuarios, 20 s: 45 peticiones, 0 fallos.
- 10 usuarios, 90 s: 448 peticiones, 133 fallos. Todos son HTTP 429 (rate limit por IP), no errores de la API.
- Latencia (respuestas exitosas, 315): p50 9 ms, p95 19 ms agregado; /events p95 30 ms; /auth/me p95 14 ms; /health/live p95 9 ms.
- Conclusion: con el rate limit activo la prueba mide el limite, no la capacidad. Para medir capacidad hace falta RATE_LIMIT_ENABLED=false en el entorno de desarrollo (decision pendiente) y reiniciar el backend.
- Pendiente: 50 y 100 usuarios con el rate limit desactivado.

## 106. PW-T03: carga de 50 y 100 usuarios con rate limit desactivado (dev)

- backend/.env (no versionado): RATE_LIMIT_ENABLED=false; backend de desarrollo recreado y healthy.
- 50 usuarios, 2 min: 2898 peticiones, 0 fallos. p50 13 ms, p95 39 ms agregado; /events p95 41 ms; /auth/me p95 40 ms.
- 100 usuarios, 2 min: 5813 peticiones, 0 fallos. p50 16 ms, p95 76 ms agregado; /events p95 85 ms; ~49 req/s.
- Sin saturacion en este rango. El login se hizo una sola vez por ejecucion (limite 5/min).
- Pendiente: restaurar RATE_LIMIT_ENABLED en dev; sin medicion por encima de 100 usuarios.

## 107. Restaurado el rate limit en dev

- Eliminada la linea RATE_LIMIT_ENABLED=false de backend/.env (no versionado); el valor por defecto True vuelve a aplicar. Backend recreado, healthy; settings.RATE_LIMIT_ENABLED = True.

## 108. Re-revision de salida a produccion (2026-12-24, commit 22d0826)

- Cinco revisores en paralelo (qa-funcional, security-auditor, connections-auditor, performance-auditor, release-engineer). Ninguno modifico el repositorio.
- Veredicto: NO-GO, con 1 Bloqueante (PR-71) y 3 Altas (PR-72, PR-73, PR-74). Detalle en 22_PRODUCTION_READINESS.md seccion 0.
- Registrados en 20_PENDING_WORK.md: PW-R20 a PW-R23.
- No verificados: PR-48, PR-49, PR-50, PR-29, PR-52 (arrastrados); caida real de Kafka y Redis; perfil de produccion en vivo; G6 con sesion real.

## 109. Lote A (parcial): ENV fail-closed (PR-72)

- backend/app/core/config.py: ENV por defecto pasa de development a production. El backend de desarrollo sigue con ENV=development desde backend/.env; los tests fijan ENV=testing.
- Verificado: suite completa del backend 416 passed, 19 skipped (contra osint_db_test); ruff app limpio; /health/live y /docs 200 en dev.
- No tocados: docker-compose*.yml, backend/.env, .env raiz (requieren OK por archivo o accion del usuario).

## 110. Lote A: REL-2 (REDIS_URL con contrasena en backend/.env)

- backend/.env (no versionado): REDIS_URL ahora incluye la contrasena de REDIS_PASSWORD (valor no registrado). Verificado: ping autenticado a Redis = True. Contenedores no afectados: compose sobrescribe REDIS_URL.
- Copia temporal de backend/.env eliminada tras la prueba.

## 111. Lote B: validacion de produccion (SEC-1, SEC-2, SEC-3, REL-9)

- backend/app/core/config.py, validate_production(): rechaza API_KEY (SEC-1); refresh mayor de 168 h y JWT_SECRET con menos de 8 caracteres distintos (SEC-2); ADMIN_PASSWORD que no cumple 10 caracteres con letra y digito (SEC-3); registro publico activo, ADMIN_USERNAME admin/administrator/root y contrasena de BD de menos de 16 caracteres (REL-9, PR-51).
- tests/core/test_config_production.py: fixture con JWT_SECRET de entropia suficiente y ADMIN_USERNAME no previsible. Ambos eran valores que ahora se rechazan.
- Verificado: cada regla se dispara con un valor malo; tests de configuracion 18 passed; suite completa 416 passed, 19 skipped; ruff app limpio; backend de desarrollo healthy y /docs 200.

## 112. Lote C: restore validado y permisos de backup (PR-73, REL-4)

- scripts/restore.sh: gzip -t antes de cualquier accion sobre la base; sale con codigo 3 si el backup esta corrupto.
- scripts/backup.sh: umask 077 y directorio con mkdir -m 700.
- Verificado en base temporal osint_lotec_test (eliminada): backup con integridad OK; backup corrupto rc 3 y la base conserva sus filas; backup valido rc 0 y restaura.
- No verificado: permisos 600/700 del backup. Git Bash en Windows no aplica umask (el fichero quedo en 644); comprobar en Linux.

## 113. Lote D (parcial): rendimiento (PERF-1, PERF-4)

- backend/app/routes/health.py: /health/live pasa a async def sin I/O (PERF-1). Medido con 100 req x10 concurrentes a /mapa/marcadores: /health/live durante carga p50 43 ms, p95 455 ms, max 909 ms (antes p50 394, p95 802, max 1375 con def). Una ejecucion, 45 muestras.
- backend/app/services/datacrim_service.py: ARCGIS_BREAKER_SECONDS de 30 a 120 (PERF-4). El timeout (5,10) no cambia: el test de resiliencia lo fija.
- Verificado: suite completa 416 passed, 19 skipped; ruff app limpio.
- No tocado: PR-74 (separar pipeline de la API y varios workers, arquitectura, PW-R23). PERF-3 (tokens por usuario de prueba) requiere crear cuentas de prueba, que necesita aprobacion.

## 114. Lote E (parcial): conexiones (CON-5, CON-6, CON-7)

- backend/app/core/cached.py: cliente Redis de @cached con socket_connect_timeout=2 y socket_timeout=2 (CON-5).
- backend/app/core/database.py: connect_timeout=5 y statement_timeout=30 s en el engine de Postgres (CON-6). Consultas de mas de 30 s fallaran; ninguna medida en vivo supera eso.
- Fuentes OSINT (sismos, sutran, bomberos, militares, noticias): TIMEOUT de 20 a 15 s (CON-7).
- Verificado: suite completa 416 passed, 19 skipped; ruff app limpio; engine carga; backend dev healthy.
- Pendiente por decision del usuario: CON-4 (Kafka en /health/ready, PR-64) y CON-3 (topics y auto-create en docker-compose.yml, archivo de produccion). Pendiente de implementar: CON-8 (Datacrim con respaldo stale). CON-9 queda como decision de PW-I04.

## 115. Lote F (parcial): release (REL-16)

- backend/.dockerignore: excluidos loadtest/, tests/, requirements-dev.txt, pytest.ini, seed_*.py, add_100_events.py, update_coords.py, uploads/ (REL-16).
- Verificado: ningun modulo de app/ importa esas rutas; imagen de backend construye; las rutas excluidas no estan en la imagen; migrations/, app/ y alembic.ini presentes; import de app.main OK con las variables de desarrollo. Imagen temporal eliminada.
- Pendiente de OK por archivo de produccion: REL-5 (frontend/nginx.conf), REL-6, REL-7, REL-8 (docker-compose.yml, docker-compose.prod.yml, backend/Dockerfile), REL-15 (Dockerfiles y compose), REL-10, REL-11, REL-12 (.github/workflows/ci.yml), REL-14 (.github/dependabot.yml).
- Pendiente de datos del usuario: REL-13 (versiones exactas de ruff y mypy; no se inventan).

## 116. Lote G (parcial): calidad y dependencias (QA-1, QA-2, PERF-6)

- QA-2: ruff --select F401 --fix en tests/ y scripts raiz (28 imports sin uso); eliminadas 2 asignaciones F841 (seed_full_data.py y tests/core/test_cached.py). ruff check . limpio.
- QA-1: backend/app/__init__.py y backend/app/utils/__init__.py vacios. mypy ya arranca: 243 errores en 41 archivos (deuda de tipado, el paso de CI es continue-on-error). No se corrigieron.
- PERF-6: framer-motion desinstalado del frontend (no tenia uso en src/).
- Verificado: backend 416 passed, 19 skipped; ruff limpio. Frontend: tsc OK, eslint 0 errores y 13 avisos, vitest 473/473, build OK.
- Pendiente: QA-4 (13 avisos exhaustive-deps) requiere revisar cada efecto para no crear bucles; PERF-7 (indice compuesto en cop_operational_tasks) es una migracion de esquema y necesita aprobacion.

## 117. Lote F (completo) y lote G (QA-4, PERF-7)

- docker-compose.yml: FRONTEND_BIND para el puerto del frontend (REL-6, por defecto 0.0.0.0); subred fija 172.28.0.0/16 en osint_network (REL-8). Aplicar requiere docker compose down y up.
- docker-compose.prod.yml: limites de memoria y CPU y stop_grace_period (REL-7); kafka-init crea los topics raw-items, nlp-results, event-results, alerts y risk-results; KAFKA_AUTO_CREATE_TOPICS_ENABLE=false en prod; backend y worker esperan a kafka-init (CON-3).
- backend/Dockerfile: --forwarded-allow-ips 172.28.0.0/16 y --timeout-graceful-shutdown 25 (REL-8). Digest fijado de python:3.12-slim.
- frontend/Dockerfile, Dockerfile.dev, nginx: node:22 en dev; digests fijados de node y nginx (REL-15); gzip_proxied any (REL-5).
- docker-compose.yml: digests de pgvector/pgvector:pg15 y redis:7 (REL-15).
- .github/workflows/ci.yml: permissions contents read (REL-10); --wait en vez de sleep 30; validacion del overlay de prod; job image-scan con Trivy v0.36.0 (REL-12); acciones a los majors actuales con commits verificados con git ls-remote (REL-11).
- .github/dependabot.yml: ecosistemas docker y github-actions (REL-14).
- Verificado: compose base y overlays validan; nginx -t OK; imagenes frontend y backend construyen; app.main importa.
- Lote G: QA-4 (exhaustive-deps): dependencias anadidas donde son acciones de store; mount-only con comentario donde el estado no debe disparar recargas (DelitoUnificado, RiskAnalytics, UsersPage, LayerItemsManager); useMemo en listas de Militares y Noticias. ESLint 0 avisos, 0 errores.
- Lote G: PERF-7: migracion c4f1a8e2d931 (ix_cop_operational_tasks_status_priority) y el modelo lo declara. Probada en base temporal (upgrade, check, downgrade, upgrade) y aplicada en osint_db tras backup.
- Verificado: backend 416 passed, 19 skipped; ruff limpio; frontend tsc OK, vitest 473/473, build OK, Playwright 15/15.
- Pendiente: REL-13 (versiones de ruff y mypy), PR-74 (plan entregado, sin implementar), PERF-3 (cuentas de prueba sin crear).

## 118. Carga de lectura (PW-T03 / PERF-3)

Escenario: LectorOsint (events 3, auth/me 2, health/live 1), think time 1-3 s, 2 min por corrida, Locust en la misma maquina que el stack de desarrollo, 100 cuentas viewer de prueba (creadas y eliminadas tras la medicion). Rate limit de middleware desactivado durante la prueba y restaurado despues.

| Usuarios | Peticiones | Fallos | req/s | p50 ms | p95 ms |
|---|---|---|---|---|---|
| 10 | 594 | 0 | 5.0 | 11 | 16 |
| 50 | 2915 | 0 | 24.4 | 12 | 49 |
| 100 | 5694 | 0 | 47.8 | 18 | 87 |

- El req/s esta acotado por el think time: con 1-3 s por usuario, 100 usuarios no son 100 req/s. Para medir el techo real hace falta subir la concurrencia sin pausas.
- Corrida inicial invalida: los tokens se emitieron con login y caducaron antes de la prueba (401 en todas las rutas autenticadas); se regeneraron con create_access_token para las cuentas loadtest. No se usan esos numeros.
- El login de 100 cuentas tardo unos 40 min por el limite de 5/min del endpoint de login (el interruptor RATE_LIMIT_ENABLED no lo cubre).

## 119. PR-74 paso 2: estado compartido entre workers

- Cortacircuitos de Datacrim (app/services/datacrim_service.py): el estado abierto se guarda en Redis (clave datacrim:arcgis_down, TTL 120 s) ademas de la copia local. Si Redis no responde, se reintenta cada 30 s en vez de en cada llamada.
- Lock de recarga de source_cache (app/core/source_cache.py): SET NX en Redis (refreshlock, TTL 180 s) para que solo un worker recargue cada clave. Desviacion del plan aprobado: el plan decia desactivar el refresco fuera del proceso de jobs, pero entonces ninguna clave se recargaria en la API; el lock compartido evita la recarga multiple sin dejar la cache sin refrescar.
- Metricas (app/core/metrics.py): con PROMETHEUS_MULTIPROC_DIR, /metrics agrega los valores de todos los procesos. Sin la variable, comportamiento anterior. Los gauges del pool usan livesum/max. Verificado con dos procesos escribiendo en el mismo directorio: 3 + 4 peticiones = 7.
- Pendiente antes de usar varios workers: definir PROMETHEUS_MULTIPROC_DIR en compose de produccion, vaciar ese directorio al arrancar el contenedor, y el valor de --workers (paso 4, requiere OK). Las estadisticas de /admin/stats siguen siendo por proceso.
- Verificado: backend 418 passed / 19 skipped (incluye 2 tests nuevos de estado compartido); ruff limpio.

## 120. PR-74 paso 3: medicion con 1, 2 y 4 workers (entorno de desarrollo)

Escenario: LectorOsint de PW-T03 (events 3, auth/me 2, health/live 1), think time 1-3 s, 100 usuarios, ramp 20/s, 2 min por corrida, Locust en la misma maquina que el stack. Backend en el mismo comando de produccion (uvicorn sin --reload, --workers N) mediante un override temporal fuera del repositorio; el contenedor se restauro al final con el compose de desarrollo. Cuentas loadtest001-100 creadas sin login HTTP (login limitado a 5/min) y eliminadas al terminar.

| Workers | Peticiones | Fallos | req/s | p50 ms | p95 ms | p99 ms | Media ms |
|---|---|---|---|---|---|---|---|
| 1 | 5821 | 0 | 48.7 | 17 | 72 | 200 | 26.2 |
| 2 | 5856 | 0 | 49.1 | 13 | 33 | 130 | 17.0 |
| 4 | 5868 | 0 | 49.1 | 13 | 26 | 94 | 14.5 |

- El req/s no cambia entre configuraciones porque lo fija el think time del cliente (100 usuarios x 1 peticion cada ~2 s); la mejora se ve en latencia. No es una prueba de saturacion: el techo real sigue sin medir (haria falta wait_time 0).
- Memoria con 4 workers durante la carga (muestreo cada 10 s): proceso supervisor ~29 MB; cada worker entre 154 y 160 MB RSS; total aproximado 660 MB frente al limite mem_limit 3g del overlay de produccion. Con 2 workers, tras la carga, cada worker ~160 MB. No se muestreo memoria durante la corrida de 1 worker (154 MB al arrancar).
- Los tres escenarios: 0 fallos, sin errores 5xx en los logs de la prueba.
- Pendiente (paso 4, requiere OK explicito): --workers en backend/Dockerfile, PROMETHEUS_MULTIPROC_DIR y limpieza de ese directorio al arrancar en docker-compose.prod.yml.

## 121. PR-74 paso 4: 2 workers en produccion

- backend/Dockerfile: CMD de uvicorn con --workers 2 (aprobado por el usuario). Pool actual por proceso (DB_POOL_SIZE 10, DB_MAX_OVERFLOW 20): maximo ~60 conexiones de la API mas ~30 del worker, bajo el limite de 100 de Postgres.
- docker-compose.prod.yml (aprobado por el usuario): PROMETHEUS_MULTIPROC_DIR=/tmp/prometheus en backend y tmpfs /tmp/prometheus con mode=1777. El tmpfs empieza vacio en cada arranque, asi que no hace falta script de limpieza.
- Verificado: `docker compose -f docker-compose.yml -f docker-compose.prod.yml config` resuelve y muestra la variable y el tmpfs (con un CORS_ORIGINS de prueba solo en el comando).
- Verificado en desarrollo (paso 3): uvicorn con --workers 2 sirve 100 usuarios con 0 fallos.
- No verificado: la imagen backend no se ha reconstruido con el nuevo CMD ni se ha levantado el perfil de produccion. El arranque real queda pendiente.
- Bloqueo previo sin cambiar: el perfil de produccion exige CORS_ORIGINS en .env raiz; hoy no esta definido (PR-71).

## 122. Re-revisión de salida a producción (2026-12-26, `aff7cfb`)

- Fases 0 a 2 de `/revision-produccion`. Solo documentación; ningún cambio de código ni de configuración. Veredicto: NO-GO, con 2 Bloqueantes y 9 Altas (`22_PRODUCTION_READINESS.md`, sección 0).
- Hallazgos nuevos PR-75 a PR-98, registrados como PW-R24 a PW-R29 y RSK-013 y RSK-014. PR-73 se reabre como Alta. PR-09 queda cerrado: la clave vigente no coincide con las del historial.
- Corrección a la sección 119: el relay de Redis solo cubría los eventos del proceso `worker`, no los que emite la API (PR-76).
- Corrección a la sección 120: esa carga no medía rutas pesadas ni saturación. Medido ahora: mezcla de 34,8 req/s con 1 worker y de 50 a 54 con 2.
- Corrección a la sección 121: el paso 4 se subió sin arrancar la imagen e introdujo PR-76, PR-78 y PR-79. No desplegar `aff7cfb` en producción.
- SEC-4 y SEC-5 siguen abiertos (PR-98 y PR-86).

## 123. Lote I: el pipeline vuelve a generar eventos y alertas (PR-75, PW-R24, RSK-013)

- **Contrato de `analyze`** (`nlp_service.py`): acepta `title` y devuelve también `language`, `event_type`, `location`, `region` y `district`. `language` es siempre "es": no hay detección de idioma.
- **Ubicación** (`extract_location`, nueva): busca por palabra completa y sin tildes en el catálogo existente; el título tiene prioridad. Los distritos que son palabras comunes ("Independencia", "Santiago") exigen contexto. Si no reconoce el lugar, devuelve None (por ejemplo, La Oroya).
- **Tipo de evento** (`event_classifier.py`): compara palabras completas y añade "huaico". Antes, por subcadena, "mar" contaba en "marcha", y nombrar un distrito bastaba para clasificar una noticia como `security`.
- **Riesgo** (`risk_consumer.py`): usa `calculate_risk(...)["score"]`. Solo crea otra alerta si los datos de NLP y de la fuente cambian el nivel; antes habría duplicado la de `process_event`.
- **Coordenadas** (`coords.py`): la búsqueda ignora tildes y mayúsculas.
- **`POST /raw-items/ingest-demo`:** deja de dar 500; si un ítem no se puede procesar, lo omite.
- **Tests:** `test_pipeline_chain.py` recorre la cadena sin simular `analyze`, `process_event` ni `calculate_risk` (falló antes del cambio con el error original). `test_nlp_consumer.py` usa `create_autospec`, que falla si la firma no coincide. Nuevos `test_nlp_contract.py` y `test_ingest_demo.py`.
- **Verificado:** backend 442 passed, 19 skipped; ruff limpio; mypy 242 errores (antes 243). En contenedores temporales con Kafka, Postgres, Redis, worker y modelo de embeddings reales: 12 mensajes enviados, 12 en `nlp-results`, `event-results` y `risk-results`, 2 en `alerts`, sin errores en el log.
- **No verificado:** ingesta real sostenida. `INGESTION_ENABLED` sigue en false.
- **Hallazgo nuevo, sin corregir:** PR-99, el riesgo no tiene en cuenta fallecidos ni heridos.

## 124. Lote J: varios workers y estabilidad (PR-76, PR-77, PR-78, PR-81, PR-82; PR-79 pendiente)

- **PR-76** (`websocket_manager.py`): con relay configurado (`WS_RELAY_PUBLISH` en el worker o `WS_RELAY_SUBSCRIBE` en la API), `broadcast_sync` publica en Redis y el suscriptor reparte a los clientes de cada proceso. El suscriptor usa `broadcast_local_sync`, así que no hay bucle. Si Redis falla, se entrega localmente. Antes la API con suscriptor entregaba solo a los clientes de su propio proceso.
- **PR-77** (`useWebSocketStore.ts`, `LiveAlertToast.tsx`): el store escuchaba nombres que el backend nunca emitía (`incident.created`…). Ahora escucha los reales: `new_incident`, `incident_updated`, `incident_deleted`, `resource_updated`, `layer_update`, `geofence_update`, `new_alert` (campos en la raíz), `decision.created`. El aviso flotante sale solo para `new_alert` con severidad alto o crítico y para `new_incident`. Nuevo `useWebSocketStore.test.ts` (contrato con el backend).
- **PR-78** (`main.py`): el arranque toma `pg_advisory_xact_lock(724074)` y crea pgvector (dentro de un savepoint) y el esquema en la misma transacción. Verificado: 2 workers arrancan sobre base vacía, `/health/ready` 200, sin errores en log.
- **PR-81** (`core/concurrency.py`, nuevo): semáforo de 25 peticiones activas por proceso; si no hay plaza en 10 s, 503 con `Retry-After: 5`. Exentos `/health/live` y WebSocket. Pruebas en `tests/core/test_concurrency_limit.py`.
- **PR-82** (`core/metrics.py`, `main.py`): la etiqueta de métrica es la plantilla de ruta (`route_label`), o `unmatched` si no hay ruta.
- **PR-79 (aplicado con OK del usuario):** `backend/Dockerfile` usa `CMD ["sh", "-c", "python -c 'import app.core.config' && exec uvicorn ..."]`. Con la imagen: configuración de producción inválida sale con código 1 sin reiniciar; con configuración válida uvicorn arranca (el arranque completo necesita la base de datos).
- **Verificado:** backend 448 passed, 19 skipped (antes 442); ruff limpio; mypy 242 errores (antes 243). Frontend: vitest 481 passed (44 archivos), `tsc -b` y `npm run lint` sin errores, `npm run build` correcto.
- **No verificado:** que un evento emitido en un worker llegue a los clientes conectados al otro en una pila real con 2 workers (PR-76); ráfaga de PR-81 y carga de PR-82 contra la imagen nueva.
- **Commits:** lote I en `a56d3dd`; lote J en `19961b9` (sin PR-79); PR-79 y el arreglo del E2E pendientes de commit.

## 125. Altas PR-73, PR-80 y PR-83

- **PR-83** (`rag_service.py:287`): la lectura buscaba `[CRITO]`, pero el contexto escribe `risk_level.upper()`, es decir `[CRITICO]`. Ahora busca `[CRITICO]`. Pruebas en `tests/services/test_rag_label.py`.
- **PR-80** (`models/file.py`): `download_url` es una propiedad del modelo que devuelve `/files/{id}/download`, la ruta autenticada que ya existe. `FileOut` la exige y antes ningún código la calculaba, así que subir y listar daban 500. El frontend no usa ese campo. Pruebas en `tests/services/test_file_download_url.py`.
- **PR-73** (`scripts/restore.sh`, diff probado): el backup se restaura en una base temporal, se comprueba que tiene tablas y solo entonces se renombra la base actual, que se conserva como `<db>_old_<fecha>`. Probado en un contenedor temporal: backup bueno restaura (rc 0); backup vacío sale con rc 4 sin tocar la base; SQL roto y gzip corrupto salen con rc 3 sin tocar la base. Las copias `_old_` ocupan disco: hay que borrarlas tras verificar.
- **Verificado:** backend 451 passed, 19 skipped; ruff limpio; mypy 242 (sin cambios).
- **Nota operativa:** al cambiar la contraseña de `osint` en el servidor, las pruebas que la tienen fija (`osint`) fallan. Las ejecuté con la contraseña de `backend/.env` y la base `osint_db_test`. Conviene que el test lea la contraseña del entorno.
- **Sin commit.**

## 126. Datacrim: último dato bueno durante 24 h (G12)

- **Qué había:** Datacrim ya tenía caché con copia de último recurso (`source_cache`), pero solo durante 25 min (TTL 300 s × factor 5). Con ArcGIS caído más de 25 min, respondía 503 tras un timeout de unos 5 s.
- **Cambio:** `source_cached` acepta `stale_factor`. Datacrim usa `DATACRIM_STALE_FACTOR = 288`, es decir 24 h. Los 7 decoradores de `datacrim_service.py` lo usan.
- **Límite:** cubre solo después de un primer dato correcto (la caché vive en memoria y en Redis). Un arranque sin datos previos sigue en 503.
- **Verificado:** 3 pruebas nuevas con reloj simulado (`test_datacrim_stale_window.py`); el comportamiento por defecto no cambia. Backend 454 passed, 19 skipped; ruff limpio; mypy 242 (sin cambios).
- **No verificado:** en la pila real, porque ArcGIS sigue caído y no hay primer dato bueno que servir. No desplegado: falta reconstruir la imagen del backend.
- **Sin commit.**

## 127. Datacrim: snapshot de respaldo (cierre de G12)

- **Decisión:** el último dato bueno se guarda en el repositorio (`backend/app/data/datacrim_snapshot.json`) y se sirve cuando ArcGIS no responde y no hay caché. G12 queda como excepción documentada.
- **Código:** `app/services/datacrim_snapshot.py` (carga, clave normalizada por firma, envoltorio `with_snapshot`). Los 7 `fetch_*` de `datacrim_service.py` usan `_datacrim_source` (caché de 24 h + snapshot).
- **Generador:** `backend/build_datacrim_snapshot.py`. Llama a la fuente en vivo; si no responde, falla sin escribir. Cubre: años disponibles, totales por año y multianual, agregado por departamento para cada año, detalle de 2024 (`robo_agravado`), provincias y distritos por defecto.
- **Verificado:** pruebas nuevas de clave y de envoltorio (`test_datacrim_snapshot.py`); backend 458 passed, 19 skipped; ruff limpio; mypy 242. El generador, ejecutado ahora, falla con `ConnectTimeout` y no escribe nada.
- **Pendiente:** generar el snapshot cuando ArcGIS responda, confirmar que el JSON se incluye en el repositorio y que la imagen lo contiene, y probar con la fuente caída. Otras combinaciones de filtros siguen en 503 si la fuente cae.
- **Sin commit.**

## 128. Datacrim oculto en la interfaz hasta restablecer la fuente

- **Decisión:** el "Mapa del Delito" (Datacrim) no se muestra en el menú ni en la ruta `/mapadelito` mientras ArcGIS del INEI no responda. La página por defecto pasa a COP.
- **Código:** `frontend/src/config/features.ts` con `DATACRIM_ENABLED = false` y `DEFAULT_PAGE`. Filtro del menú en `components/sidebar/Sidebar.tsx`; ruta condicional y redirecciones en `App.tsx`.
- **Reversión:** poner `DATACRIM_ENABLED = true` cuando la fuente vuelva a responder, junto con el snapshot (ver sección 127).
- **Verificado:** `tsc -b` sin errores, `npm run lint` sin errores, Vitest 481/481, `npm run build` correcto.
- **Sin commit.**

## 129. Lote K (código): PR-89 y PR-84

- **PR-89 (timeline 500):** `IncidentTimelineEntry.id` pasa de `str` a `UUID`. Con `str`, cualquier actualización del incidente daba 500 (`ValidationError` por UUID). Pruebas: `tests/routes/test_c2_timeline.py` (2).
- **PR-84 (`validate_production`):** `ENV=""` ya cuenta como producción (antes era desarrollo); `JWT_ALGORITHM` debe ser HS256/384/512; la contraseña de Redis debe tener al menos 16 caracteres. Pruebas: `tests/core/test_config_pr84.py` (10).
- **Verificado:** suite backend 470 passed, 19 skipped (`osint_db_test`); ruff limpio; mypy 242 (sin cambios).
- **Commit:** `3a3518a` (push a main). CI verde.
- **Despliegue (2026-12-26):** imagen del backend reconstruida desde `3a3518a` y `backend`/`worker` recreados con `--force-recreate`, sin tocar volúmenes. Verificado: `/health/ready` 200, `/docs` 404, contenedores healthy, `ENV=production`, `JWT_ALGORITHM=HS256`, contraseña de Redis de 48 caracteres, sin traceback en los últimos 3 minutos de backend ni worker.
