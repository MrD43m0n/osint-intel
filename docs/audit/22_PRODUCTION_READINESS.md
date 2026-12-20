# 22. Informe de Salida a Producción (GO / NO-GO)

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha de revisión** | 2026-12-19 |
| **Commit evaluado** | `d94ff8a` (rama `main`) |
| **Orquestador** | skill `/revision-produccion` (Fases 0–2) |
| **Agentes** | `qa-funcional`, `security-auditor`, `connections-auditor`, `performance-auditor`, `release-engineer` |
| **Veredicto** | **NO-GO** — 6 hallazgos Bloqueantes y 16 Altos abiertos |

Todo lo afirmado aquí sale de comandos ejecutados durante la revisión (evidencia y scripts en el scratchpad de la sesión; extractos citados por hallazgo). Lo que no se pudo ejecutar figura en la sección 6 como "no verificado". En las Fases 0–2 no se modificó código ni configuración.

---

## 1. Resumen ejecutivo

La aplicación **funciona en local** para la mayoría de pantallas (Bomberos, Sismos, Noticias, Militares, Riesgo, SITREP, Recursos, Tareas, Usuarios, Auditoría cargan sin errores de consola) y no tiene vulnerabilidades conocidas en dependencias (`pip-audit` y `npm audit` en 0). Pero **no puede ir a producción todavía**, por cuatro bloques de problemas:

1. **Seguridad de acceso (crítico):** cualquiera puede registrarse como administrador sin autenticarse, los módulos SITREP y C2 responden y aceptan escrituras sin login, y un usuario de solo lectura puede borrar incidentes y capas del COP.
2. **Despliegue roto:** el contenedor del backend no arranca (driver de Postgres), la imagen del frontend no se construye fuera de CI, la imagen del backend incluiría `backend/.env` con secretos, y el `docker-compose.yml` expone Postgres/Redis/Kafka con contraseñas por defecto.
3. **Funcionalidad visible rota:** la pantalla de inicio (`/mapadelito`, Datacrim) se cuelga porque el ArcGIS del INEI no responde y no hay caché ni corte; el mapa táctico COP no pinta ninguna capa (`/api/api/...` 404 y formato incompatible); el pipeline Kafka no consume mensajes (rebalanceo perpetuo); SUTRAN muestra "0 alertas" cuando su fuente está caída.
4. **Rendimiento y calidad:** detrás de nginx todos los usuarios compartirían un cupo de 60 peticiones/min (en la prueba de carga el 98 % fueron 429); con 20 usuarios concurrentes el mapa y el dashboard suben a p95 > 4 s; el CI está en rojo desde el primer job (ruff: 995 errores) y la suite de backend tiene 20 fallos y tests que se cuelgan descargando modelos.

**Lo que está bien:** no hay bloqueo del event loop (todas las rutas son `def`), el bundle está bien dividido (ningún chunk > 500 KB, rutas con `React.lazy`), CORS está cerrado, no se desactiva la verificación TLS en ninguna fuente, las migraciones Alembic ya funcionan sobre una base vacía (PW-I04 resuelto), y las rutas de administración (`/users`, `/admin`, `/audit`) sí exigen rol admin.

---

## 2. Checklist GO / NO-GO

| # | Criterio | Estado | Evidencia |
|---|---|---|---|
| G1 | 0 Bloqueantes; Altas cerradas o aceptadas | **NO** | 6 Bloqueantes, 16 Altas (sección 3) |
| G2 | `pytest` completo en verde, sin cuelgues | **NO** | 220 pass / 20 fail / 3 skip; 2 archivos colgados descargando el modelo de HuggingFace (PR-20) |
| G3 | `vitest`, `tsc`, `eslint`, `build` en verde | **Parcial** | vitest 446/1 (locale), tsc OK, build OK, eslint 26 errores (PR-34) |
| G4 | Playwright E2E en verde contra la app | **Parcial** | 15/15 con backend mockeado y Chrome del sistema; navegadores de Playwright no instalados; sin E2E contra backend real |
| G5 | Ninguna ruta OpenAPI con 5xx | **Parcial** | 0 × 5xx en 79 GET; pero `POST /ai/query` siempre 500 (PR-29) y 9 rutas Datacrim > 20 s (PR-16) |
| G6 | Todas las pantallas sin errores | **NO** | `/mapadelito` timeout 30 s; `/cop` 7 × 404 (PR-15, PR-16) |
| G7 | Sin vulnerabilidades altas/críticas en dependencias | **SÍ** | `pip-audit -r requirements.txt` 0; `npm audit --omit=dev` 0 (resultado no reproducible mientras las versiones no estén fijadas, PR-44) |
| G8 | Sin credenciales por defecto; `validate_production()` efectivo | **NO** | PR-06, PR-09, PR-27 |
| G9 | `alembic upgrade head` sobre base vacía | **SÍ** | 33 tablas, `alembic check` limpio; falta `stamp head` en bases existentes (PR-37) |
| G10 | CI sin `continue-on-error` en jobs críticos | **NO** | CI rojo desde backend-lint (PR-19) |
| G11 | Imágenes construyen y arrancan con healthcheck OK | **NO** | backend no arranca (PR-03), frontend no construye (PR-04) |
| G12 | p95 < 300 ms cacheado / < 3 s en frío; carga sin errores | **NO** | p95 4,0–4,4 s con 20 concurrentes; 98 % de 429 en carga (PR-11, PR-18) |

---

## 3. Hallazgos consolidados

IDs de origen: `SEC-*` seguridad, `CON-*` conexiones, `PERF-*` rendimiento, `QA-*` funcional, `REL-*` release. "Prod" = toca archivos de producción (diff con OK explícito del usuario).

### Bloqueantes

| ID | Hallazgo | Origen | Prod | Corrige |
|---|---|---|---|---|
| PR-01 | `POST /auth/register` sin autenticación acepta `role=admin` → cualquiera se crea administrador (`routes/auth.py:48-56`, `schemas/user.py:10`) | SEC-1 | no | orquestador |
| PR-02 | Routers `/sitrep/*` y `/c2/*` (c2_enhanced) sin autenticación, incluidas escrituras, DELETE y `POST /c2/seed-risk-demo`; 77 de 160 operaciones sin `security` (`sitrep.py:21`, `c2_enhanced.py:28`) | SEC-2 | no | orquestador |
| PR-03 | El contenedor del backend no arranca: `sqlalchemy>=2.0.25` sin tope instala 2.1, que con `postgresql://` busca psycopg v3 (no instalado). Probado con `docker run`: `ModuleNotFoundError: psycopg`. Afecta también a CI (`ci.yml:71,128`) y a `conftest.py` | CON-1, REL-1 | sí | release-engineer |
| PR-04 | La imagen del frontend no se construye fuera de CI: falta `frontend/.dockerignore` y se copia el `node_modules` de Windows (`node.exe: not found`); además `npx vite build` salta `tsc` y `npm install` ignora el lockfile | REL-2 | sí | release-engineer |
| PR-05 | `backend/.dockerignore` no excluye `.env`: la imagen construida en un servidor contendría JWT_SECRET, contraseña del admin y API keys | REL-3 | sí | release-engineer |
| PR-06 | `docker-compose.yml` no apto para producción: `DB_PASSWORD` por defecto activo, Postgres/Redis/Kafka/Zookeeper publicados en `0.0.0.0`, Redis sin contraseña (`PING` sin credenciales OK), Kafka PLAINTEXT, sin `restart`/límites/healthchecks completos, `ENV` nunca es `production` | REL-4, SEC-7 | sí | release-engineer |

### Altas

| ID | Hallazgo | Origen | Prod | Corrige |
|---|---|---|---|---|
| PR-07 | Sin control de rol en 40 escrituras: un `viewer` puede borrar incidentes, capas, geocercas y activos críticos, entrenar modelos (`/ml/train`) e ingerir datos (probado en vivo) | SEC-3 | no | orquestador |
| PR-08 | XSS almacenado posible en el mapa COP (`LayerRenderer.tsx:7-18` interpola `style_config` sin escapar; `schemas/cop.py` lo acepta libre), token y refresh en `localStorage`, y el SPA sin CSP/HSTS/X-Frame-Options (nginx sin `add_header`) | SEC-4, REL-11 | sí (nginx) | frontend-cop-specialist + orquestador + release-engineer |
| PR-09 | Contraseña del admin por defecto versionada (`.env.example:52`, `run.sh:71`, `LoginPage.test.tsx`), igual en el `.env` vivo, y `main.py:62-66` la restablece en cada arranque | SEC-5 | sí (`.env*`) | release-engineer + orquestador |
| PR-10 | El refresh token se acepta como access token (`core/auth.py:79-88`, `ws_auth.py:44`); access 24 h, refresh 7 días; sin revocación ni invalidación al cambiar contraseña | SEC-6 | no | orquestador |
| PR-11 | Detrás de nginx todos los clientes comparten IP (uvicorn sin `--proxy-headers`): rate limit global de 60/min para toda la organización, `/health` también limitado, auditoría con IP del proxy. Carga: 7883 de 8046 respuestas fueron 429 | SEC-8, REL-7, PERF-1 | sí (Dockerfile) | release-engineer + orquestador |
| PR-12 | El rate limiter queda abierto (fail-open) si Redis cae y añade ~1 s por petición; nunca usa el limitador en memoria (`rate_limiter.py:43-88`) | CON-6, SEC-8 | no | orquestador |
| PR-13 | El bloqueo anti fuerza bruta cuenta también los logins correctos y cuenta doble los fallidos: bloqueo tras 2 fallos; el 4.º login correcto en 15 min da 429 (`auth.py:96,104`) | SEC-9, QA-2 | no | orquestador |
| PR-14 | Pipeline Kafka en rebalanceo perpetuo: consumidores recreados cada segundo sin `close()`, mismo `group_id` para las 3 etapas; 6 miembros con 0 particiones, 34 conexiones abiertas. El flujo raw-items → NLP → eventos → riesgo → alertas no procesa | CON-2 | no | pipeline-engineer |
| PR-15 | Mapa táctico COP sin datos: `LayerRenderer` pide `/api/api/...` (7 × 404 en Chrome real) y las respuestas de las fuentes son objetos (`{reportes:[]}`, buckets de SUTRAN) con `latitud/longitud`, no listas con `lat/lng`; el error se traga en silencio | CON-3, QA-4 | no | frontend-cop-specialist |
| PR-16 | Datacrim: el ArcGIS del INEI no responde (timeout TCP 21 s); sin caché ni corte, `/datacrim/years` > 200 s y otras 8 rutas > 20 s; la pantalla de inicio `/mapadelito` no carga y las peticiones ocupan el threadpool y arrastran otras rutas | CON-5, QA-6, PERF-2 | no | pipeline-engineer |
| PR-17 | SUTRAN: el HTTPS de `gis.sutran.gob.pe` presenta el certificado autofirmado de un firewall WatchGuard (problema del servidor, no del antivirus); por HTTP responde bien. La app muestra "0 alertas" cuando la fuente falla. **Requiere decisión del usuario** (usar HTTP para datos públicos) | CON-4 | no | pipeline-engineer |
| PR-18 | `source_cache` decodifica el JSON dentro de un lock global en cada acierto: con 20 concurrentes el mapa y el dashboard pasan de ~67 ms a p95 > 4 s | PERF-3 | no | pipeline-engineer |
| PR-19 | CI en rojo desde el primer job: ruff sin versión ni configuración da 995 errores, `ruff format` 97 archivos, mypy no llega a correr (módulo duplicado); `integration-test` no puede levantar el compose (`backend/.env` inexistente en el runner) | REL-5, REL-6, QA-8 | sí (CI) | release-engineer + orquestador |
| PR-20 | Suite de backend no hermética: 12 tests de NLP descargan el modelo de HuggingFace y se cuelgan (causa del cuelgue de `pytest`), `test_e2e.py` apunta a `:8000` y escribe datos, tests obsoletos (`/health/detailed`, skips de websocket), los tests comparten Redis db 0 y `RATE_LIMIT_ENABLED` no se usa | QA-1, QA-3, QA-9 | no | test-writer |
| PR-21 | Imagen del backend: el build original supera 15 min (PyTorch con CUDA); con torch CPU 577 s y 3 GB; corre como root, sin multi-stage; el modelo de embeddings se descarga en runtime (falla en red aislada) | REL-9, REL-10, QA-1 | sí | release-engineer |
| PR-22 | nginx corta subidas > 1 MB (sin `client_max_body_size`; el backend admite 20 MB) | REL-8, SEC-16 | sí | release-engineer |

### Medias

| ID | Hallazgo | Origen | Prod |
|---|---|---|---|
| PR-23 | `/health/ready` devuelve 200 con la BD caída; el healthcheck usa `/health`; `detail` expone host y error; `uptime_seconds` es en realidad la duración del chequeo | CON-7, QA-12 | sí |
| PR-24 | `/sismos/reportes`, `/cnat/eventos`, `/noticias/` dan 500 si la BD cae aunque la fuente externa responda (upsert sin `try`) | CON-8 | no |
| PR-25 | WebSockets: Vite no hace proxy de `/ws`, `/c2/ws`, `/uploads` (sin eventos en vivo en dev); nginx sin `proxy_read_timeout` y sin heartbeat → cortes cada 60 s | CON-9, REL-16 | sí |
| PR-26 | nginx: sin caché de assets, token WS en `access_log`, arranque falla si `backend` no resuelve, TLS sin terminar | REL-11 | sí |
| PR-27 | `validate_production()` débil (longitud de JWT_SECRET, política de contraseñas, API key comparada con `==` y mapeada al primer admin, `refresh` usa `settings.JWT_SECRET`) y `config.py:94-101` escribe la contraseña de BD en el log | SEC-10, SEC-7, CON-12 | no |
| PR-28 | Expuestos sin auth: `/metrics` (telemetría), fuentes OSINT/dashboard/mapa (amplifican peticiones a terceros), `/uploads` como `StaticFiles` | SEC-11 | sí (nginx) |
| PR-29 | `POST /ai/query` siempre 500: `:embedding::vector` no se enlaza (`rag_service.py:76,79`) | SEC-12 | no |
| PR-30 | Recarga en frío al vencer cada TTL (dashboard 12,7 s, militares 4,6 s) sin servir dato viejo mientras revalida; `/sutran/rutas-alternas` 25 s sin caché | PERF-5, QA-7 | no |
| PR-31 | `@cached` no actúa en `kpis/entities/event_types/sources/cop` (orden de decoradores) y, si se corrige el orden, daría 500 (clave con `db`) | PERF-4 | no |
| PR-32 | Un solo proceso uvicorn; no se pueden añadir workers porque pipeline y scheduler viven en el proceso de la API (duplicaría la ingesta) | PERF-6 | sí |
| PR-33 | Respuestas grandes sin paginar: `/militares/` 870 KB, `/sismos/reportes` 630 KB, `/mapa/marcadores` 256 KB | PERF-7 | no |
| PR-34 | `npm run lint`: 26 errores y 11 avisos (13 `set-state-in-effect`, 9 `no-explicit-any`, …) | QA-11 | no |
| PR-35 | Descargas y miniaturas de adjuntos del COP con `<a href>`/`<img src>` → 401 (no envían el token). Inferido por código | QA-5 | no |
| PR-36 | 10 de 12 feeds RSS de la ingesta rotos (404/403/HTML) y `feedparser.parse(url)` sin timeout | CON-10 | no |
| PR-37 | `osint_db` no tiene `alembic_version` (el esquema lo crea `create_all`); hay que hacer `alembic stamp head` y migrar antes de arrancar en producción | CON-11 | sí (procedimiento) |
| PR-38 | `scripts/backup.sh` y `restore.sh` no funcionan tal cual (sin `pg_dump` en el host, sin `PGPASSWORD`, `read -p` interactivo); `/admin/backups` sin volumen; restauración nunca probada | REL-12 | sí |
| PR-39 | `continue-on-error` en CI (npm audit ya endurecible; migration-test probablemente pasa) y sin despliegue automatizado (PW-I03; requiere servidor y secretos) | REL-13, REL-14 | sí |

### Bajas

| ID | Hallazgo | Origen |
|---|---|---|
| PR-40 | El compose usa `postgres:15` sin pgvector (CI usa `pgvector/pgvector:pg15`): `CREATE EXTENSION vector` falla en silencio y el RAG cae a búsqueda en memoria | REL-15 |
| PR-41 | 21 variables de `config.py` sin documentar en `.env.example`; topics Kafka con 1 partición y auto-creación; timeouts de fuentes de 20–30 s | CON-12 |
| PR-42 | WebSocket con token en query string y sin comprobar `type`/`is_active` | SEC-14 |
| PR-43 | Sin retención ni purga de datos personales (`audit_logs`, `raw_items`) — RSK-008 parcial; la revisión legal sigue siendo PW-S02 | SEC-15 |
| PR-44 | 39 de 45 dependencias de backend con `>=` (builds no reproducibles) | SEC-16 |
| PR-45 | `DELETE /files/{id}` con id no UUID da 500 | SEC-13 |
| PR-46 | `DelitoUnificadoPage` usa `toLocaleString()` sin `"es-PE"` (test dependiente del locale) | QA-10 |
| PR-47 | Índices `ix_*_id` duplicados con la PK en `events`/`alerts`/`audit_logs`; Google Fonts externo (no funciona en red aislada); `recharts` sin uso | PERF-9, PERF-10 |

### Descartados o confirmados como correctos

- **PW-I04 (baseline Alembic):** resuelto; `alembic upgrade head` funciona sobre base vacía (CON-11).
- **Bloqueo del event loop:** descartado; todas las rutas son `def` y `/health/live` responde en ~17 ms con 8 peticiones lentas en paralelo (PERF-8).
- **S-01 secretos en compose / S-03 CORS abierto:** mitigados (SEC). **S-04:** no mitigado, reubicado (PR-09).
- **`verify=False`:** no existe en ninguna fuente (SEC).
- **Bundle del frontend:** correcto (PERF-9). **React StrictMode:** solo duplica peticiones en dev.
- **Dependencias:** sin vulnerabilidades conocidas (G7).
- **Kafka caído:** la app degrada sin caerse (CON-12).

---

## 4. Lotes de corrección propuestos

Cada lote se ejecuta con `/revision-produccion corregir <lote>` tras aprobación; cada hallazgo se verifica antes de pasar al siguiente.

| Lote | Contenido | Toca producción | Motivo |
|---|---|---|---|
| **1. Seguridad crítica (código)** | PR-01, PR-02, PR-07, PR-10, PR-13, PR-12, PR-29, PR-45 + tests de autorización | no | Cierra el acceso no autorizado sin tocar despliegue |
| **2. Arranque y despliegue** | PR-03, PR-04, PR-05, PR-06, PR-22, PR-11, PR-21, PR-23, PR-09 | **sí** (diff por archivo con tu OK) | Sin esto no hay contenedores que funcionen |
| **3. Funcionalidad visible** | PR-16, PR-15, PR-14, PR-18, PR-30, PR-24, PR-25, PR-17 (con tu decisión sobre HTTP) | parcial (nginx de PR-25) | Pantalla de inicio, COP, pipeline y rendimiento |
| **4. Calidad y CI** | PR-19, PR-20, PR-34, PR-31, PR-46 | sí (CI) | Puerta de calidad confiable |
| **5. Resto** | PR-08, PR-26, PR-27, PR-28, PR-32, PR-33, PR-35–PR-47 | varios | Endurecimiento y deuda |

**Estado del Lote 1 (2026-12-19):** aplicado en código, sin commit (ver `19_CHANGES_APPLIED.md`, sección 54). Cerrados: PR-01, PR-02, PR-07, PR-12, PR-13, PR-29, PR-45. Parcial: PR-10 (se rechaza el refresh token como access; falta la revocación y reducir el access token). Verificado con la suite: 241 pasan y 19 fallan, todos previos a este lote. Pendiente de verificación en vivo: reiniciar el backend y probar registro, SITREP sin token y escritura con `viewer`.

**Estado del Lote 3 (2026-12-20):** completado en código y committed en `9c280c2` (PR-14, 15, 16, 17, 18, 24, 25, 30). PR-16 además muestra aviso en la interfaz cuando Datacrim no responde (503 + `role="alert"`; sección 69 de `19_CHANGES_APPLIED.md`), pendiente de verificar en la suite de backend con Postgres arriba.

PR-08 (XSS) es Alta pero va al lote 5 porque su mitigación de fondo depende de las cabeceras de nginx (lote 2) y del cambio de rol del lote 1, que ya reduce quién puede escribir capas; puede adelantarse si se prefiere.

---

## 5. Datos creados durante la revisión (pendientes de limpieza, no se borró nada)

| Dato | Creado por | Acción sugerida |
|---|---|---|
| Usuario `qa_viewer_revision` (id 2, rol viewer) | security-auditor (prueba de autorización) | borrar desde `/users` |
| 10 filas en `raw_items` (ids 1–10, `https://demo.source/N`) | security-auditor (`/raw-items/ingest-demo` no validó el parámetro) | `DELETE FROM raw_items WHERE id BETWEEN 1 AND 10` |
| Entradas `user.login_failed` de `qa_nonexistent_lockout_rev*` en `audit_logs` | security-auditor | dejar (son trazas de auditoría) o purgar |
| Base `osint_db_test` | qa-funcional (la usan los tests por defecto) | mantener para tests o `DROP DATABASE osint_db_test` |
| Caché de build de Docker (varios GB) | release-engineer | `docker builder prune` |
| Caché parcial de HuggingFace (209 KB) | tests de backend | ninguna |

**Incidente:** durante la revisión Docker Desktop detuvo de forma ordenada los 4 contenedores de infraestructura (log de Postgres: *fast shutdown request*, 20:20:41 hora local). Ningún agente ejecutó `stop`/`down`; coincidió con builds de imágenes de varios GB en paralelo. El orquestador los volvió a levantar y los agentes repitieron las pruebas afectadas.

## 6. No verificado

- Creación real de un admin vía `/auth/register` (confirmado por código; no se creó para no dejar un admin).
- Explotación real del XSS del COP (no se escribieron capas maliciosas).
- Comportamiento real tras nginx (PR-11, PR-25): no se levantó el stack completo en contenedores.
- E2E Playwright contra backend real y con los navegadores de Playwright (no instalados).
- Ejecuciones reales de GitHub Actions (`gh` sin autenticar); conclusión basada en reproducción local.
- Rutas con parámetros que requieren datos (eventos, alertas, incidentes, SITREP, archivos): la base de desarrollo no tiene esos datos.
- Rendimiento con volumen real de datos (tablas casi vacías) y con el backend en modo producción (multi-worker).
- Restauración de backups.
