# 17. Registro de Riesgos

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha de creación** | Julio 2026 |
| **Última actualización** | Julio 2026 |
| **Propietario** | Equipo técnico / Equipo de operaciones |
| **Ciclo de revisión** | Mensual |

---

## 1. Matriz de Calificación

### Severidad

| Nivel | Valor | Descripción |
|-------|-------|-------------|
| Crítica | 5 | Pérdida total de datos o servicio prolongada |
| Alta | 4 | Degradación significativa del servicio o exposición de datos sensibles |
| Media | 3 | Impacto moderado, mitigable con controles existentes |
| Baja | 2 | Inconveniente menor, resolvible con esfuerzo bajo |
| Informativa | 1 | Riesgo identificado sin impacto actual significativo |

### Probabilidad

| Nivel | Valor | Descripción |
|-------|-------|-------------|
| Alta | 5 | Probable que ocurra en los próximos 6 meses |
| Media-Alta | 4 | Posible que ocurra en el próximo año |
| Media | 3 | Podría ocurrir bajo circunstancias adversas |
| Baja | 2 | Poco probable pero posible |
| Muy Baja | 1 | Extremadamente improbable |

### Cálculo de Prioridad

```
Prioridad = Severidad × Probabilidad

Crítica:  20–25    → Acción inmediata
Alta:     12–19    → Acción en 1-2 semanas
Media:     8–11    → Planificar en 1-2 meses
Baja:      4–7     → Monitorear
```

---

## 2. Registro de Riesgos

### RSK-001: Fallo de Nodo Único

| Campo | Valor |
|-------|-------|
| **ID** | RSK-001 |
| **Título** | Fallo de servidor único deja la plataforma fuera de servicio |
| **Descripción** | La plataforma se ejecuta en un solo nodo Docker Compose. Un fallo de hardware, kernel panic, o saturación de recursos deja la plataforma fuera de servicio para todos los usuarios sin alternativa. |
| **Componente** | Infraestructura (FastAPI + PostgreSQL + Redis + Kafka) |
| **Impacto** | Plataforma inaccesible, pérdida de datos en tránsito (Kafka buffer), analistas sin herramientas |
| **Severidad** | 5 (Crítica) |
| **Probabilidad** | 4 (Media-Alta) — Servidor físico/virtual con MTBF finito |
| **Prioridad** | 20 — Crítica |
| **Esfuerzo de mitigación** | Alto (2-4 semanas: multi-node + LB) |
| **Estado** | Abierto |
| **Mitigación actual** | Ninguna |
| **Mitigación propuesta** | Load balancer nginx + segundo nodo warm standby + health check automation |
| **Propietario** | Equipo de infraestructura |

---

### RSK-002: Pérdida de Datos por Fallo de Almacenamiento

| Campo | Valor |
|-------|-------|
| **ID** | RSK-002 |
| **Título** | Pérdida de datos por fallo de disco sin backup verificado |
| **Descripción** | Scripts de backup existen (pg_dump diario) pero no se ha verificado la recuperación. Un fallo de disco podría resultar en pérdida de todos los datos si el backup no es recuperable. |
| **Componente** | PostgreSQL, almacenamiento |
| **Impacto** | Pérdida histórica de inteligencia, eventos, alertas, y configuraciones |
| **Severidad** | 5 (Crítica) |
| **Probabilidad** | 3 (Media) — Disco con RAID reduce probabilidad pero no la elimina |
| **Prioridad** | 15 — Alta |
| **Esfuerzo de mitigación** | Medio (1-2 semanas: exercise formal + DR site) |
| **Estado** | Abierto |
| **Mitigación actual** | Scripts de backup/restore con verificación SHA-256 |
| **Mitigación propuesta** | Exercise formal de DR documentado + backup off-site + WAL archiving |
| **Propietario** | Equipo de operaciones |

---

### RSK-003: Acceso No Autorizado a Datos Sensibles

| Campo | Valor |
|-------|-------|
| **ID** | RSK-003 |
| **Título** | Compromiso de autenticación permite acceso a datos de inteligencia |
| **Descripción** | Sin pentest formal, vulnerabilidades en JWT implementation, weak secrets, o bypass de autorización podrían permitir acceso no autorizado a eventos, alertas, y datos de fuentes OSINT. |
| **Componente** | Backend (auth, API, database) |
| **Impacto** | Exposición de información clasificada, compromiso de fuentes, daño reputacional |
| **Severidad** | 5 (Crítica) |
| **Probabilidad** | 3 (Media) — Autenticación JWT implementada pero no auditada externamente |
| **Prioridad** | 15 — Alta |
| **Esfuerzo de mitigación** | Alto (2-4 semanas: pentest + fix + re-audit) |
| **Estado** | Abierto |
| **Mitigación actual** | JWT con expiración (`backend/app/core/auth.py:52,65`, 24h access / 168h refresh), rate limiting por endpoint + lockout dedicado de fuerza bruta en login (`backend/app/core/rate_limiter.py:93-103,165-179`, 5 intentos/60s + bloqueo adicional de 3 intentos/900s por usuario+IP), CORS restringido a orígenes explícitos (no `*`, `backend/app/core/config.py:29,83-87`), headers OWASP completos incluyendo CSP y HSTS en producción (`backend/app/main.py:146-156`), y audit log de intentos de login exitosos/fallidos (`backend/app/routes/auth.py:54,66`, `backend/app/core/auth.py:112-135`) |
| **Mitigación propuesta** | Pentest por tercero independiente + corrección de hallazgos + MFA |
| **Revisión 2026-12-19** | La revisión de salida a producción (`22_PRODUCTION_READINESS.md`) **materializa** este riesgo con evidencia: auto-registro como admin sin autenticación (PR-01), SITREP y C2 sin autenticación incluidas escrituras (PR-02), escrituras sin control de rol (PR-07), refresh token aceptado como access y sin revocación (PR-10), y rate limit/lockout por IP del proxy (PR-11). Probabilidad efectiva **5 (muy alta)** hasta cerrar PW-R01. La mitigación "lockout de fuerza bruta" descrita arriba es defectuosa (PR-13). |
| **Propietario** | Equipo de seguridad |

---

### RSK-004: Fallo de Kafka por Broker Único

| Campo | Valor |
|-------|-------|
| **ID** | RSK-004 |
| **Título** | Pérdida de mensajes del pipeline por fallo del broker Kafka |
| **Descripción** | Kafka opera con un solo broker y replication-factor=1. Si el broker falla, los mensajes en cola (raw-items, nlp-results, event-results, risk-results, alerts) se pierden permanentemente. |
| **Componente** | Apache Kafka (pipeline de procesamiento) |
| **Impacto** | Pérdida de items ingeridos, gap en cadena de inteligencia, datos incompletos |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 3 (Media) — Single broker sin redundancia |
| **Prioridad** | 12 — Alta |
| **Esfuerzo de mitigación** | Alto (2-3 semanas: cluster de 3 brokers) |
| **Estado** | Abierto |
| **Mitigación actual** | Ninguna |
| **Mitigación propuesta** | Kafka cluster con 3 brokers, replication-factor=3, idempotent producer |
| **Decisión 2026-12-23** | Aceptado para red interna: PLAINTEXT en Kafka y perfil de producción sin puertos publicados. El riesgo de broker único sigue abierto. |
| **Propietario** | Equipo de infraestructura |

---

### RSK-005: Fallo de Redis sin Persistencia

| Campo | Valor |
|-------|-------|
| **ID** | RSK-005 |
| **Título** | Pérdida de estado de rate limiting y caché por fallo de Redis |
| **Descripción** | Redis se ejecuta sin configuración de persistencia (sin RDB ni AOF). Un reinicio o fallo pierde todo: rate limits, cache de eventos, estado de entidades, y métricas en memoria. |
| **Componente** | Redis 7 |
| **Impacto** | Rate limiting se reinicia (posible abuso temporal), caché perdida (degradación de performance), pérdida de métricas en memoria |
| **Severidad** | 3 (Media) |
| **Probabilidad** | 2 (Baja) — Un reinicio de contenedor u host ya no causa pérdida de datos gracias a AOF + volumen persistente; el escenario remanente es fallo de disco o corrupción del volumen (sin Sentinel para failover) |
| **Prioridad** | 6 — Baja |
| **Esfuerzo de mitigación** | Bajo (Redis Sentinel pendiente para failover completo; AOF + volumen ya aplicados) |
| **Estado** | Mitigado parcialmente |
| **Mitigación actual** | Graceful degradation (fallback in-memory si Redis cae) + Redis AOF (`--appendonly yes --appendfsync everysec`) y volumen `redis_data:/data` configurados en `docker-compose.yml` (ronda de mejora, ver `docs/audit/19_CHANGES_APPLIED.md`); pendiente de verificación real en un entorno con Docker disponible (no se pudo levantar el stack en el entorno donde se aplicó el cambio) |
| **Mitigación propuesta** | Redis Sentinel para failover (PW-I01, alta disponibilidad multi-nodo) |
| **Decisión 2026-12-23** | Caché de digests de fuentes en Redis con TTL de 24 h aceptado. Si se vacía la base, borrar las claves de digest para forzar la reescritura. |
| **Propietario** | Equipo de infraestructura |

---

### RSK-006: Corrupción de Base de Datos

| Campo | Valor |
|-------|-------|
| **ID** | RSK-006 |
| **Título** | Corrupción de datos en PostgreSQL por queries defectuosos o migraciones fallidas |
| **Descripción** | Sin test de migraciones en CI, sin point-in-time recovery (PITR), y sin WAL archiving. Una migración fallida o query malformado podría corromper datos sin posibilidad de recuperación puntual. |
| **Componente** | PostgreSQL 15 |
| **Impacto** | Pérdida de integridad de datos, reconstructión manual, downtime prolongado |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 2 (Baja) — Migraciones con Alembic, pero sin testing automatizado |
| **Prioridad** | 8 — Media |
| **Esfuerzo de mitigación** | Medio (1 semana: PITR + WAL archiving + migration testing) |
| **Estado** | Abierto |
| **Mitigación actual** | Backups diarios con pg_dump + migration testing en CI (alembic upgrade head verificado en cada push, job `backend-migration-test` en `.github/workflows/ci.yml`, no bloqueante — ver hallazgo en `19_CHANGES_APPLIED.md`: la migración baseline actual no crea las tablas base, por lo que hoy falla contra una BD vacía; el job queda para detectar regresiones en migraciones nuevas y hacer visible la brecha). (2026-12-05, PW-I04 en `20_PENDING_WORK.md`) La migración baseline (`71175197a3d9_initial_schema.py`) ya fue corregida para incluir los `create_table` de las 31 tablas base; verificado de punta a punta con una SQLite local (`upgrade head` → `downgrade base` → `upgrade head` sin errores), pero **pendiente de confirmación real en el job de CI contra Postgres** antes de quitar el `continue-on-error: true` — ver sección 13 de `19_CHANGES_APPLIED.md` y nota de avance de PW-I04 |
| **Mitigación propuesta** | WAL archiving + PITR + read replicas (migration testing en CI ya implementado parcialmente — ver mitigación actual) |
| **Propietario** | Equipo de base de datos |

---

### RSK-007: Degradación del Modelo NLP

| Campo | Valor |
|-------|-------|
| **ID** | RSK-007 |
| **Título** | Degradación del rendimiento del pipeline NLP por cambios en datos o modelos |
| **Descripción** | El pipeline NLP (spaCy NER + sentence-transformers embeddings) depende de modelos estáticos. Sin monitoreo de calidad NLP, la degradación silenciosa (menor accuracy en NER, embeddings desalineados) pasaría desapercibida. |
| **Componente** | NLP Pipeline (nlp_consumer.py, embedding_service, nlp_service) |
| **Impacto** | Clasificación incorrecta de eventos, reducción en calidad de alertas, falsos positivos/negativos |
| **Severidad** | 3 (Media) |
| **Probabilidad** | 3 (Media) — Modelos estáticos con drift de datos |
| **Prioridad** | 9 — Media |
| **Esfuerzo de mitigación** | Medio (1-2 semanas: NLP quality metrics + monitoring) |
| **Estado** | Abierto |
| **Mitigación actual** | Risk engine versioning (v2.3.0) permite rastrear qué versión evaluó. (2026-12-05) Se expusieron vía `/metrics` dos señales base de calidad NLP, como fundamento para un drift detection futuro: `nlp_embedding_norm` (norma L2 de cada embedding generado por `embedding_service._cached_encode()`, con cobertura real en el pipeline en vivo vía `event_engine.py`) y `nlp_classifier_confidence` (confianza `predict_proba`/similitud coseno de `classifier_trainer.classify()`, labeled por método `trained`/`zero_shot`; hoy solo con cobertura real vía `POST /ml/classify`/`POST /ml/zero-shot`, porque el pipeline de streaming en vivo todavía no invoca al clasificador — ver `docs/audit/19_CHANGES_APPLIED.md` sección 14). No es drift detection ni dashboard, solo la instrumentación base. (2026-12-14, ver sección 35 de `19_CHANGES_APPLIED.md`) Se integró `classify()` en `nlp_consumer.py` (ítem 6 de `docs/FASE_5_IA_ML.md`, resuelto): cada item del pipeline en vivo ahora invoca al clasificador ML (campos aditivos `ml_category`/`ml_confidence`/`ml_method`, sin afectar `event_type` ni ninguna decisión de negocio existente), así que `nlp_classifier_confidence` ya tiene cobertura real end-to-end desde la ingesta real, no solo desde los endpoints manuales. Pendiente: medir el impacto en latencia del embedding adicional por item, y decidir si `ml_category`/`ml_confidence` se usan algún día para una decisión real del motor de riesgo |
| **Mitigación propuesta** | NLP quality dashboard + drift detection + retraining schedule (pendiente) |
| **Propietario** | Equipo de ML |

---

### RSK-008: Incumplimiento de Ley de Protección de Datos

| Campo | Valor |
|-------|-------|
| **ID** | RSK-008 |
| **Título** | Violación de la Ley 29733 por manejo inadecuado de datos personales |
| **Descripción** | La plataforma procesa datos que pueden incluir información personal (eventos, personas mencionadas en OSINT). Sin revisión de compliance con la Ley de Protección de Datos Personales del Perú, podrían existir violaciones en: consentimiento, retención, acceso, y rectificación. |
| **Componente** | Legal / Compliance / Todos los componentes que almacenan datos personales |
| **Impacto** | Sanciones legales, daño reputacional institucional, responsabilidad personal de funcionarios |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 4 (Media-Alta) — Sin revisión de compliance, procesamiento activo de datos |
| **Prioridad** | 16 — Alta |
| **Esfuerzo de mitigación** | Alto (2-3 meses: revisión legal + implementación de controles) |
| **Estado** | Abierto |
| **Mitigación actual** | Política de retención configurable (30 días backup, no especificado para datos) |
| **Mitigación propuesta** | Revisión legal formal + privacy impact assessment + controles de consentimiento + right to erasure |
| **Decisión 2026-12-23** | Retención desactivada (`RETENTION_ENABLED=false`) hasta la revisión legal (PW-S02). Riesgo aceptado mientras no haya dictamen. |
| **Propietario** | Equipo legal + Equipo técnico |

---

### RSK-009: Dependencia de Persona Clave

| Campo | Valor |
|-------|-------|
| **ID** | RSK-009 |
| **Título** | Conocimiento concentrado en un solo desarrollador |
| **Descripción** | El proyecto fue desarrollado principalmente por un equipo reducido. El conocimiento sobre decisiones de arquitectura, configuraciones específicas, y operaciones del pipeline no está documentado formalmente. |
| **Componente** | Equipo / Operaciones / Documentación |
| **Impacto** | Incapacidad de mantener, escalar, o recuperar el sistema si la persona clave no está disponible |
| **Severidad** | 3 (Media) |
| **Probabilidad** | 3 (Media) — Riesgo humano inherente a equipos pequeños |
| **Prioridad** | 9 — Media |
| **Esfuerzo de mitigación** | Medio (2-4 semanas: documentación + knowledge transfer) |
| **Estado** | Abierto |
| **Mitigación actual** | Documentación técnica extensa (INFORME_TECNICO, ISO 25010, fases documentadas) |
| **Mitigación propuesta** | Architecture Decision Records + runbooks operacionales + pair programming + documentación de incidentes |
| **Propietario** | Líder técnico |

---

### RSK-010: Ataque a Cadena de Suministro

| Campo | Valor |
|-------|-------|
| **ID** | RSK-010 |
| **Título** | Compromiso de dependencias de terceros (supply chain attack) |
| **Descripción** | El proyecto depende de ~50+ paquetes Python y ~100+ paquetes npm. Un paquete comprometido (tipo event-stream, ua-parser-js) podría inyectar código malicioso. PyTorch y spaCy son dependencias de alto riesgo por su tamaño y complejidad. |
| **Componente** | Todas las dependencias (Python + npm) |
| **Impacto** | Backdoor en la plataforma, robo de credenciales, acceso no autorizado, exfiltración de datos |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 2 (Baja) — Riesgo bajo pero impacto catastrófico |
| **Prioridad** | 8 — Media |
| **Esfuerzo de mitigación** | Medio (1-2 semanas: lock files + scanning + SBOM) |
| **Estado** | Mitigado |
| **Mitigación actual** | Dependabot configurado (`.github/dependabot.yml`: `pip` en `/backend`, `npm` en `/frontend`, chequeo semanal). `pip-audit` y `npm audit --audit-level=high` corren de verdad en CI (`.github/workflows/ci.yml`, jobs `backend-lint` y `frontend-lint`) — corrige discrepancia detectada en esta ronda: el campo anterior decía "pip-audit en CI/CD" pero el workflow no lo ejecutaba. Ambos steps nuevos son **no bloqueantes** (`continue-on-error: true`) a propósito, porque ya existen vulnerabilidades conocidas sin triar (ver `docs/audit/19_CHANGES_APPLIED.md` para el detalle real encontrado). (2026-12-14, ver sección 33 de `19_CHANGES_APPLIED.md`) Se migró `python-jose` → `PyJWT` en los 4 archivos que lo usaban, eliminando de `requirements.txt` y del entorno tanto `python-jose` (sin fix upstream para CVE-2024-33663/PYSEC-2024-232) como su dependencia transitiva `ecdsa` 0.19.2 (vulnerable a Minerva timing attack, sin fix) — confirmado con `pip show`/`pip list` que ninguno de los dos sigue instalado. Tests de autenticación (20 passed) y `pytest -m "service or core"` sin regresiones. (2026-12-15, ver sección 42 de `19_CHANGES_APPLIED.md`) Se corrió `npm audit fix` real en frontend/, cerrando el cabo suelto de las dependencias npm: 17 vulnerabilidades conocidas (9 moderate, 7 high, 1 critical — `cross-spawn`, `react-router-dom`/`react-router`, `vite`, `zod`, etc.) resueltas sin `--force` (todas semver-compatibles, ningún paquete directo subió de MAJOR). Segundo `npm audit` confirma 0 vulnerabilidades; build, tests unitarios (363 pasando), E2E (8 pasando) y lint/tsc sin regresiones. Riesgo residual explícito (de fondo, no cerrable por `npm audit`): un paquete comprometido sin CVE todavía (supply-chain attack real) no sería detectado por esta herramienta; no se corrió SBOM ni verificación de integridad de lockfile |
| **Mitigación propuesta** | SBOM generation + Trivy image scanning + hash pinning + decidir y aplicar cuándo `pip-audit`/`npm audit` deben bloquear el build (las vulnerabilidades conocidas de `python-jose`/`ecdsa` y de npm ya están todas resueltas; el paso pendiente es la decisión de hacer estos checks bloqueantes en CI) |
| **Propietario** | Equipo de seguridad |

---

### RSK-011: Indisponibilidad por rutas anónimas costosas

| Campo | Valor |
|-------|-------|
| **ID** | RSK-011 |
| **Título** | Denegación de servicio con peticiones anónimas a rutas de alto coste |
| **Descripción** | La API corre en un solo proceso (PR-32). `/sutran/rutas-alternas`, sin autenticación, devuelve 65,7 MB y bloquea el proceso entre 13 y 18 s por llamada (PR-49); los GET de fuentes escriben en la BD fila por fila (PR-63). Un cliente dentro de su cupo de 20/min mantiene la API casi siempre congelada y puede hacer fallar el healthcheck. |
| **Componente** | Backend (rutas de fuentes OSINT, `source_cache`, uvicorn) |
| **Impacto** | Sala situacional sin servicio durante incidentes |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 3 (Media) — basta una URL pública conocida |
| **Prioridad** | 12 — Alta |
| **Esfuerzo de mitigación** | Medio |
| **Estado** | Abierto (identificado 2026-12-21) |
| **Mitigación actual** | Rate limit por IP (20/min en fuentes externas); caché de fuentes |
| **Mitigación propuesta** | PW-R05 (PR-49: filtrar por región, auth y bytes precomputados) y PW-R08 (PR-32: pipeline en worker y varios workers; PR-63) |
| **Propietario** | Equipo de backend |

---

### RSK-012: Exposición de credenciales y tokens en producción

| Campo | Valor |
|-------|-------|
| **ID** | RSK-012 |
| **Título** | Credenciales por defecto, registro abierto y tokens en claro o en logs |
| **Descripción** | La contraseña del admin por defecto está versionada y se restablece en cada arranque (PR-09); cualquiera puede registrarse y leer todos los datos (PR-51); los JWT del WebSocket quedan en los logs de nginx y uvicorn (PR-52); no hay TLS (PR-53); `validate_production()` se puede eludir y el compose no fija `ENV=production` (PR-27, PR-06). |
| **Componente** | Autenticación, `frontend/nginx.conf`, `docker-compose.yml`, `run.sh`, `.env.example` |
| **Impacto** | Acceso no autorizado a incidentes y datos personales; suplantación de analistas |
| **Severidad** | 5 (Crítica) |
| **Probabilidad** | 3 (Media) |
| **Prioridad** | 15 — Alta |
| **Esfuerzo de mitigación** | Bajo-medio (diffs de despliegue ya preparados) |
| **Estado** | Abierto (identificado 2026-12-21; relacionado con RSK-003 y RSK-008) |
| **Mitigación actual** | Escrituras protegidas por rol (PR-01, PR-02, PR-07 cerrados); contraseñas de Postgres y Redis obligatorias; servicios internos solo en 127.0.0.1 |
| **Mitigación propuesta** | PW-R06 (PR-09, PR-51, PR-27) y PW-R07 (PR-52, PR-53, PR-06) |
| **Decisión 2026-12-23** | Aceptados: tokens en `localStorage` con CSP como mitigación (PR-67); TLS diferido mientras la red sea interna (PR-53); `DB_PASSWORD=osint` solo en desarrollo. PR-09, PR-51 y PR-27 siguen en PW-R06. |
| **Propietario** | Equipo de seguridad |

### RSK-013: Pérdida silenciosa de eventos y alertas

| Campo | Valor |
|-------|-------|
| **ID** | RSK-013 |
| **Título** | Pérdida silenciosa de eventos y alertas |
| **Descripción** | El pipeline descarta todos los mensajes sin dejar de aparecer como sano (PR-75), y los avisos en vivo no llegan a todos los analistas (PR-76, PR-77). |
| **Componente** | Consumidores de `services/streaming/`, `websocket_manager.py`, `useWebSocketStore.ts` |
| **Impacto** | La sala situacional no recibe eventos ni alertas y nada lo indica |
| **Severidad** | 5 (Crítica) |
| **Probabilidad** | 3 (Media) |
| **Prioridad** | 15 — Alta (25 antes del lote I) |
| **Esfuerzo de mitigación** | Medio |
| **Estado** | Abierto (identificado 2026-12-26) |
| **Mitigación actual** | PR-75 corregido el 2026-12-26 con test de la cadena completa; sondeo de incidentes cada 30 s. Siguen abiertos PR-76 y PR-77, y el worker aparece sano aunque fallen todos los mensajes |
| **Mitigación propuesta** | PW-R25 |

### RSK-014: Caída de la API por ráfagas o por crecimiento de métricas

| Campo | Valor |
|-------|-------|
| **ID** | RSK-014 |
| **Título** | Caída de la API por ráfagas o por crecimiento de métricas |
| **Descripción** | Una ráfaga agota el pool y bloquea la API unos 32 s (PR-81). Las URL distintas crean series de métricas permanentes, sin autenticación (PR-82). |
| **Componente** | `backend/app/main.py`, `core/database.py`, `core/metrics.py` |
| **Impacto** | Indisponibilidad temporal o agotamiento de memoria del contenedor |
| **Severidad** | 4 (Alta) |
| **Probabilidad** | 4 (Media-Alta) |
| **Prioridad** | 16 — Alta |
| **Esfuerzo de mitigación** | Bajo-medio |
| **Estado** | Abierto (identificado 2026-12-26) |
| **Mitigación actual** | Rate limiting (no evita ninguno de los dos casos); límite de memoria del contenedor |
| **Mitigación propuesta** | PW-R25 |

---

## 3. Resumen de Prioridades

```
RSK-008 (Compliance)    ████████████████████  16  🔴 Alta — Acción en 2 semanas
RSK-001 (Single Node)   ████████████████████  20  🔴 Crítica — Acción inmediata
RSK-003 (Acceso)        ███████████████       15  🔴 Alta — Acción en 2 semanas
RSK-002 (Data Loss)     ███████████████       15  🔴 Alta — Acción en 2 semanas
RSK-004 (Kafka)         ████████████          12  ⚠️  Alta — Planificar en 1 mes
RSK-007 (NLP Drift)     █████████             9   ⚠️  Media — Planificar en 2 meses
RSK-009 (Key Person)    █████████             9   ⚠️  Media — Planificar en 2 meses
RSK-006 (DB Corrupt)    ████████              8   ⚠️  Media — Planificar en 2 meses
RSK-010 (Supply Chain)  ████████              8   ⚠️  Media — Planificar en 2 meses (mitigado: python-jose/ecdsa y npm audit ya resueltos; queda SBOM/Trivy/hash pinning y decidir bloqueo en CI)
RSK-005 (Redis)         ██████                6   🟢 Baja — Monitorear (mitigado parcialmente: AOF + volumen; falta Sentinel)
```

---

## 4. Matriz de Riesgos (Impacto vs. Probabilidad)

```
Probabilidad
    5 │
    4 │                    RSK-008
    3 │                    RSK-004   RSK-007   RSK-009
    2 │          RSK-005   RSK-006   RSK-010
    1 │
      └────────────────────────────────────────────
         1         2         3         4         5
                     Severidad
    │ RSK-001 (5,4) = 20  │  RSK-002 (5,3) = 15  │  RSK-003 (5,3) = 15  │
```

---

## 5. Plan de Mitigación por Prioridad

### Acción Inmediata (esta semana)

> 2026-12-21: RSK-011 (PW-R05, PW-R08) y RSK-012 (PW-R06, PW-R07) entran en acción inmediata; ver `22_PRODUCTION_READINESS.md`.

| Riesgo | Mitigación | Esfuerzo |
|--------|------------|----------|
| RSK-001 | Documentar como limitación conocida, planificar segundo nodo | Bajo |
| RSK-002 | Ejecutar exercise de backup/restore, documentar resultados | Bajo |
| RSK-003 | Iniciar proceso de pentest con tercero | Bajo (booking) |

### Corto plazo (1-4 semanas)

| Riesgo | Mitigación | Esfuerzo |
|--------|------------|----------|
| RSK-001 | Despliegue multi-node con load balancer | Alto |
| RSK-002 | WAL archiving + backup off-site | Medio |
| RSK-004 | Kafka cluster 3 brokers | Alto |

### Mediano plazo (1-3 meses)

| Riesgo | Mitigación | Esfuerzo |
|--------|------------|----------|
| RSK-003 | Pentest + correcciones + MFA | Alto |
| RSK-006 | PITR + migration testing en CI | Medio |
| RSK-007 | NLP quality metrics + drift detection | Medio |
| RSK-008 | Revisión legal + privacy impact assessment | Alto |
| RSK-009 | ADRs + runbooks + knowledge transfer | Medio |
| RSK-010 | SBOM + hash pinning + Trivy + Dependabot | Medio |

### Monitorear (sin acción inmediata)

| Riesgo | Mitigación | Esfuerzo |
|--------|------------|----------|
| RSK-005 | Redis AOF (`--appendfsync everysec`) + volumen persistente ya aplicados (`docker-compose.yml`); Redis Sentinel para failover queda como parte de PW-I01 (HA deployment) | Bajo (restante: Sentinel, cubierto por PW-I01) |

---

## 6. Revisión de Riesgos

| Fecha | Acción | Responsable |
|-------|--------|-------------|
| Mensual | Revisar registro y actualizar calificaciones | Líder técnico |
| Post-incidente | Actualizar riesgos relevantes | Equipo de operaciones |
| 2026-12-23 | Decisiones aceptadas en RSK-004, RSK-005, RSK-008 y RSK-012; PW-R07 y PW-R08 en progreso | Líder técnico |
| 2026-12-26 | Añadidos RSK-013 y RSK-014 tras la re-revisión sobre `aff7cfb`; ver `22_PRODUCTION_READINESS.md` sección 0 | Orquestador de `/revision-produccion` |
| Trimestral | Revisar mitigaciones y cerrar riesgos mitigados | Equipo completo |
| Anual | Revisión completa + auditoría externa | Dirección + externos |
