# 22. Informe de Salida a Producción (GO / NO-GO)

| Campo | Valor |
|-------|-------|
| **Proyecto** | OSINT Intel |
| **Fecha de revisión** | 2026-12-26 (re-revisión sobre `aff7cfb`; anteriores: 2026-12-24 sobre `22d0826` y 2026-12-21 sobre `8168bf2`) |
| **Commit evaluado** | `aff7cfb` (rama `main`, CI verde en los 9 jobs). Sección 0-bis: `22d0826`. Secciones 1 a 7: `8168bf2` |
| **Orquestador** | skill `/revision-produccion` (Fases 0–2) |
| **Agentes** | `qa-funcional`, `security-auditor`, `connections-auditor`, `performance-auditor`, `release-engineer` |
| **Veredicto** | **GO con condiciones** (2026-12-26, decisión del responsable). Condiciones aceptadas: (1) G12 como excepción documentada: Datacrim sin snapshot mientras ArcGIS no responda, y el módulo oculto en la interfaz (`DATACRIM_ENABLED=false`); (2) G5: los 500 de `/c2/incidents/{id}/timeline` (PR-89) y de `/files` (PR-80) corregidos en código y desplegados, sin prueba con datos reales; (3) G4, G6, G10 y G11 parciales (ver sección 10); (4) Medias y Bajas abiertas, incluidos PR-91, PR-94 y PR-95, que requieren acción humana o decisión. Detalle en la sección 10 |

Todo lo afirmado aquí sale de comandos ejecutados durante la revisión. La evidencia en bruto y los scripts quedaron en el scratchpad de la sesión (`revision/<agente>/`). Lo que no se pudo ejecutar figura en la sección 7 como "no verificado". En las Fases 0–2 no se modificó código ni configuración del repositorio.

---

## 0. Re-revisión 2026-12-26 (commit `aff7cfb`, CI verde en los 9 jobs)

**Veredicto: NO-GO.** La revisión encontró 2 Bloqueantes y 9 Altas. Tras el lote I (PR-75) y el lote J (PR-76, 77, 78, 81, 82) quedan 1 Bloqueante y 3 Altas (PR-73, 80, 83). PR-79 se aplicó después. Revisaron `qa-funcional`, `security-auditor`, `connections-auditor`, `performance-auditor` y `release-engineer`, sin modificar el repositorio. Evidencias en `revision/rev4/<agente>/` del scratchpad de la sesión.

Tres causas explican que estos fallos no se vieran antes, aun con el CI en verde:

- La base de desarrollo casi no tiene datos y `INGESTION_ENABLED=false`: varias rutas y todo el pipeline no se habían ejercitado.
- Algunos tests sustituyen la función real por una con otra firma, y los E2E simulan toda la API.
- El CI valida el perfil de producción con `config -q`, pero nunca lo arranca.

PR-76, PR-78 y PR-79 los introdujo el paso 4 de PR-74 (`--workers 2`, commit `aff7cfb`), subido sin haber arrancado la imagen con el nuevo CMD. No afectan al entorno de desarrollo, que usa un solo proceso.

### 0.1 Bloqueantes y Altas

| ID | Severidad | Hallazgo y evidencia | Origen | Prod. | Corrige |
|---|---|---|---|---|---|
| PR-71 | **Cerrado (2026-12-26, acción del usuario)**; era Bloqueante | Configuración de producción aplicada con la pila levantada desde cero: `CORS_ORIGINS` = IP de la máquina host (`http://192.168.101.81:3000`) en el `.env` raíz; contraseña de `osint` rotada con `ALTER USER` y guardada en ambos `.env` (32 caracteres, coincide); `ADMIN_USERNAME` cambiado en `backend/.env`; pila bajada sin `-v` y levantada con `docker-compose.yml` + `docker-compose.prod.yml`; red en 172.28.0.0/16. Comprobado: `ENV=production`, `validate_production()` pasa, `/health/ready` 200, frontend 200, sin errores en logs de backend ni worker. | REL-1, CON-1 | sí | Usuario |
| PR-75 | **Cerrado (lote I)**; era Bloqueante | Verificado con Kafka, Postgres y worker reales en contenedores temporales: 12 de 12 mensajes llegan a `risk-results`, con evento y alerta (19 §123). Antes: **El pipeline no genera ningún evento ni alerta.** Tres contratos rotos en serie: `nlp_consumer.py:54` pasa `title` a `analyze()`, que no lo acepta (`nlp_service.py:168`); `analyze()` no devuelve `language` ni `event_type`; `risk_consumer.py:60` usa como número el dict de `calculate_risk()`. Reproducido con Kafka y worker reales: 3 mensajes en `raw-items`, 0 en `nlp-results`; 5 en `nlp-results`, 0 en `risk-results`. El worker sigue `healthy`. Existe desde el commit inicial. `test_nlp_consumer.py:65` simula `analyze` con otra firma. También rompe `POST /raw-items/ingest-demo` (`raw_items.py:73`) | QA-1, QA-5, REL-17 | no | `pipeline-engineer` + `test-writer` |
| PR-76 | **Cerrado en código (lote J, sin commit): el relay Redis reparte cada evento una vez por proceso y, si Redis falla, cae a entrega local. Era** Alta | **Con 2 workers, los eventos emitidos por la API solo llegan a parte de los clientes.** `broadcast_sync` publica en Redis solo con `WS_RELAY_PUBLISH`, que solo activa el servicio `worker`. Medido: 100/100 entregas con 1 worker, 66/100 con 2. Activar la variable en la API no basta: el suscriptor llama a `broadcast_sync` y haría un bucle | CON-17, PERF-11 | no (en código) | `pipeline-engineer` + `test-writer` |
| PR-77 | **Cerrado en código (lote J, sin commit): nombres de evento alineados con el backend; `new_alert` lee sus campos de la raíz. Era** Alta | **El COP ignora casi todos los eventos en vivo.** El backend emite `new_incident`, `incident_updated`, `new_alert`...; `useWebSocketStore.ts` espera `incident.created`, `critical_alert.created`... La pantalla dice "En vivo" y depende del sondeo de 30 s. Reabre PR-50 de extremo a extremo | CON-18 | no | `frontend-cop-specialist` |
| PR-78 | **Cerrado en código (lote J, sin commit): el arranque toma un lock de sesión en Postgres y crea pgvector y el esquema dentro de él. Verificado: 2 workers arrancan sobre base vacía, `/health/ready` 200, sin errores en log. Era** Alta | **El primer arranque sobre base vacía falla** porque los 2 workers ejecutan `create_all` a la vez (`main.py:32`). 6 de 6 en release, 5 de 5 en conexiones. `restart: unless-stopped` lo recupera con un reinicio. Corrección con advisory lock probada 5 de 5 | CON-19, SEC-11, REL-18 | no | `pipeline-engineer` |
| PR-79 | **Cerrado en código (2026-12-26, aplicado con OK del usuario): el CMD valida la configuración antes de uvicorn. Probado con la imagen: configuración inválida sale con código 1 sin reiniciar; configuración válida arranca uvicorn. Era** Alta | **Con configuración inválida, el backend entra en bucle en vez de salir.** uvicorn relanza los workers: 115 errores FATAL y 6.958 líneas de log en cerca de 1 min. Corrección probada: validar antes de lanzar uvicorn en el CMD (exit 1) | REL-19 | sí (`backend/Dockerfile`) | `release-engineer` (diff) |
| PR-80 | **Cerrado (2026-12-26, lote K/L; código y prueba)**; era Alta | **Subir y listar adjuntos da 500.** `schemas/file.py:13` exige `download_url` y nadie lo calcula. El archivo sí se guarda, así que reintentar duplica. La interfaz no muestra el error | SEC-8, QA-2, REL-20 | no | orquestador + `frontend-cop-specialist` + `test-writer` |
| PR-81 | **Cerrado en código (lote J, sin commit): límite de 25 peticiones activas por proceso, con 503 y `Retry-After` si no hay plaza en 10 s; liveness y WebSocket exentos. Medición de la ráfaga pendiente. Era** Alta | **Una ráfaga bloquea la API unos 32 s.** Con el limitador activo y 1 worker, un solo viewer con 100 GET `/events` a la vez: 39 × 500, p50 32 s. Pool de 30 conexiones frente a 40 hilos, sin `pool_timeout` (mecanismo inferido del código). Con 2 workers el umbral sube, pero el fallo sigue. Prototipo con semáforo de 25 por proceso: 300 × 200, máx. 4,2 s | PERF-9, CON-20 | no | orquestador + `test-writer` |
| PR-82 | **Cerrado en código (lote J, sin commit): las métricas usan la plantilla de ruta (`/events/{event_id}`) o `unmatched`. Era** Alta | **Las métricas consumen memoria sin límite, sin autenticación.** `main.py:131` etiqueta con la URL literal y cuenta también los 404 y 429. 30.000 GET anónimos en 94 s: contenedor de 254 a 789 MiB y `/metrics` de 43 MB. Corrección: etiquetar con la plantilla de ruta | PERF-10 | no | orquestador |
| PR-83 | **Cerrado (2026-12-26, lote K/L; código y prueba)**; era Alta | **`/ai/query` niega que haya eventos críticos y cuenta mal.** `rag_service.py:287` busca `[CRITO]` y el contexto escribe `[CRITICO]` | QA-4 | no | `pipeline-engineer` + `test-writer` |
| PR-73 | **Cerrado (2026-12-26, lote K/L; PR-73 con el diff probado)**; era Alta | **`restore.sh` aún puede dejar la base vacía.** `gzip -t` detecta el truncado, pero un gzip válido con SQL roto (rc 3) o vacío (rc 0) deja 0 tablas. Corrección probada: restaurar en base temporal e intercambiar | REL-21 | sí (`scripts/`) | `release-engineer` (diff) |

**PR-74** sigue abierto. 2 workers suben el techo de la mezcla de 34,8 a 50-54 req/s (el límite es `cpus: 2.0`), pero no se cierra hasta resolver PR-76, PR-78, PR-79 y PR-81.

### 0.2 Medias

| ID | Hallazgo | Origen | Prod. |
|---|---|---|---|
| PR-84 | `validate_production()` incompleta: `ENV=""` equivale a desarrollo (`config.py:98`, resto de PR-72) y acepta contraseñas de admin comunes, clave de Redis `x`, `DATABASE_URL` sin contraseña y `JWT_ALGORITHM=none` | SEC-9, SEC-12 | no |
| PR-85 | Un `X-Request-ID` de unos 2.800 caracteres o más hace fallar la auditoría: `POST /users` da 500, pero el usuario queda creado y sin registro | SEC-10 | no |
| PR-86 | WebSocket sin límite de handshake ni de conexiones por usuario; sigue abierto tras desactivar al usuario; el store del COP reabre el socket después de `disconnect()` y se acumulan | SEC-13, CON-21 (confirma SEC-5, CON-15) | no |
| PR-87 | La contraseña del admin vuelve a la de `.env` en cada arranque, sin auditoría (`main.py:61-66`) | SEC-16 | no |
| PR-88 | Detrás de un terminador TLS todos comparten IP: 5 logins/min para toda la institución (inferido en parte). Ligado a PR-53 | SEC-15 | sí |
| PR-89 | `GET /c2/incidents/{id}/timeline` da 500 con cualquier incidente (`c2_enhanced.py:167`, `id: str` frente a UUID). Ninguna pantalla la usa hoy | QA-3 | no |
| PR-90 | Datacrim: una respuesta no JSON de ArcGIS da 500 o ceros falsos con 200. Resto de PR-16; sin copia de respaldo (CON-8) y unos 5 s en frío (PERF-15) | QA-6, PERF-15 | no |
| PR-91 | Una base creada por el arranque no tiene `alembic_version`: `alembic upgrade head` da `DuplicateTable`. Falta el paso `stamp head` (no probado en esta ronda) o un servicio de migración | REL-22, CON-19 | sí |
| PR-92 | `README.md:63` y `docker-compose.dev.yml` dicen que el compose base es producción; no nombran `docker-compose.prod.yml` | REL-23 | sí |
| PR-93 | CI: publica `:latest` sin esperar a Trivy; `Ingest demo data` recibe 401 y queda verde; el perfil de producción no se arranca; pip-audit y mypy no bloquean (243 errores; `call-arg` habría detectado PR-75); ruff y mypy sin versión (REL-13) | REL-24, QA-9 | sí |
| PR-94 | Backups sin programar, sin los adjuntos (`uploads_data`) y sin cifrar | REL-25 | sí |
| PR-95 | Imágenes de infraestructura con CVE: `cp-kafka:7.5.0` 265 HIGH y 7 CRITICAL; `pgvector:pg15` 37 HIGH y 1 CRITICAL. Kafka no se publica al host en producción | REL-26 | sí |
| PR-96 | Listas completas: 20-31 req/s con 2 workers y caché caliente en sismos, militares y mapa. Confirma PR-33 (sismos y mapa aceptados) | PERF-12 | no |
| PR-97 | Búsqueda semántica sin índice: 792 ms con 5.000 eventos (`embedding` es `Text`). Además, un fallo de pgvector da 500 (QA-7) | PERF-14, QA-7 | esquema |

| PR-99 | **El riesgo no refleja la gravedad.** Detectado al verificar PR-75: un terremoto de magnitud 7.2 con 12 fallecidos obtiene 0,503 (medio), menos que una marcha pacífica en Lima (0,573). `extract_impact` calcula fallecidos y heridos, pero el motor de riesgo no los usa. Requiere decidir la calibración | Lote I | no |

### 0.3 Bajas (PR-98)

- **API y datos:** carga concurrente inicial de `/c2/layers` da 500 (CON-22); mensaje Kafka nulo no tolerado (CON-24); `seed-risk-demo` da 500 sin incidentes (QA-8); `GET /raw-items/alerts/realtime` borra lo que lee (PERF-17); `/audit` sin índice en `created_at` (PERF-16).
- **Seguridad:** `/health` muestra excepciones a anónimos (SEC-14, confirma SEC-4); validación incompleta de usuarios (SEC-17); el tiempo de login revela si el usuario existe (SEC-18); fórmulas en la exportación CSV (SEC-19).
- **Operación:** el modelo de `/ml/train` solo se actualiza en un proceso (CON-23); 8 variables sin documentar (CON-25); gauges de workers muertos, `kafka-init` sin `set -e` y logs de uvicorn en texto plano (REL-27); coste de los middlewares (PERF-13); `/health` dentro del límite de peticiones (PERF-8).

### 0.4 Checklist GO / NO-GO

| # | Criterio | Estado | Evidencia |
|---|---|---|---|
| G1 | 0 Bloqueantes; Altas cerradas o aceptadas | **Cumple** | 0 Bloqueantes y 0 Altas abiertas |
| G2 | `pytest` completo en verde | **SÍ** | 442 passed, 19 skipped (12 con modelo HF, 7 E2E), 0 failed, tras el lote I |
| G3 | `vitest`, `tsc`, `eslint`, `build` | **SÍ** | 473/473; 0 errores; build 1,81 s |
| G4 | Playwright contra la app | **Parcial** | 15/15, pero simula toda la API |
| G5 | Ninguna ruta con 5xx | **NO** | En vivo solo 503 controlados de Datacrim. Con datos: 500 en `/files` y `/c2/incidents/{id}/timeline` |
| G6 | Pantallas sin errores de consola | **Parcial** | 15/15 cargan con sesión real en Chromium. `/mapadelito` registra los 503 del INEI. Fue un recorrido de carga, no de uso |
| G7 | Sin vulnerabilidades altas o críticas en dependencias | **SÍ** | `pip-audit`: 1 moderada en Pillow, sin parche ni uso de la función afectada; `npm audit --omit=dev`: 0. No cubre imágenes de infraestructura (PR-95) |
| G8 | Sin credenciales por defecto; `validate_production()` | **Parcial** | Funciona en el perfil de producción; faltan PR-84 y PR-71 |
| G9 | `alembic upgrade head` en base vacía | **SÍ** | 4 migraciones hasta `c4f1a8e2d931`; check, downgrade y upgrade limpios. Ver PR-91 |
| G10 | CI sin `continue-on-error` en jobs críticos | **Parcial** | Quedan mypy y pip-audit; PR-93 |
| G11 | Imágenes construyen y arrancan | **Parcial** | Construyen y llegan a healthy; el primer arranque falla (PR-78) |
| G12 | p95 y carga | **Cumple con excepción** | Un usuario: p95 en caliente máx. 136 ms. Carga 20 usuarios 60 s: 1532 peticiones, 0 errores, p95 69 ms (medido en instancia aislada, limitador desactivado). Ráfaga 100 a /events: 100 × 200, p95 1,19 s. Datacrim: con ArcGIS caído sirve su último dato bueno durante 24 h; sin ningún dato previo responde 503 hasta que se genere el snapshot (`backend/build_datacrim_snapshot.py`, requiere que ArcGIS responda). Excepción documentada

### 0.5 Verificado en esta re-revisión

- **Perfil de producción aislado, por primera vez:** todos los servicios healthy en 1 min 52 s, con 1 reinicio del backend (PR-78); 2 workers sin root; `/metrics` agrega ambos (61 de 61); `kafka-init` crea los 5 topics; nginx, WebSocket y CORS correctos; parada del backend en 1,7 s.
- **Conexiones Postgres:** 60 medidas con 2 workers de API; máximo teórico total de 91 a 93 de 100. Un tercer worker no cabe con el pool actual.
- **Memoria:** unos 153 MB por worker de API y unos 640 MB con el modelo cargado; contenedor en 1,07 GiB de 3 GB.
- **Acceso:** sin token solo responden `/health*` y `/metrics` (este último, bloqueado por nginx); 54 escrituras dan 401. El bloqueo de login se comparte entre workers.
- **Cerrados:** PR-10, PR-27, PR-29 (el 500 original), PR-48, PR-49, PR-51, PR-52, PR-56, PR-57, PR-58, PR-59, PR-61, PR-63, PR-68, PR-70. PR-09 queda cerrado: la clave vigente no coincide con ninguna del historial.

### 0.6 Lotes propuestos (requieren aprobación)

| Lote | Contenido | Toca producción |
|---|---|---|
| **A. Usuario** | PR-71 | sí (`.env`) |
| **I. Pipeline (aplicado)** | PR-75, con test de la cadena sin simular `analyze` ni `calculate_risk` | no |
| **J. Varios workers y estabilidad** | PR-76, PR-77, PR-78, PR-79, PR-81, PR-82 | solo PR-79 (`backend/Dockerfile`) |
| **K. Funcionalidad** | PR-80, PR-83, PR-89, PR-90, PR-99 (con decisión de calibración) | no |
| **L. Operación** | PR-73, PR-91, PR-92, PR-93, PR-94, PR-95 | sí, diff por archivo |
| **M. Seguridad** | PR-84, PR-85, PR-86, PR-87, PR-88 | solo PR-88 |
| **N. Rendimiento y Bajas** | PR-96, PR-97, PR-98 | parcial |

Orden recomendado: J, K, L, M, N. El veredicto cambia con A, J, K y PR-73 del lote L. PR-79 conviene aplicarlo antes de que el usuario complete PR-71.

### 0.7 No verificado

- Datacrim con datos reales (el INEI no respondía), ingesta real sostenida, y caída real de Postgres, Redis o Kafka del stack.
- Los 12 tests con el modelo de HuggingFace (faltan los pesos en el host).
- Build sin caché, `alembic stamp head` en una instalación nueva, `cp-zookeeper` con Trivy, carga a través de nginx.
- IP real del cliente en un host Linux o tras un terminador TLS.

### 0.8 Datos y recursos de la revisión

Contenedores, redes, imágenes y bases `rev4_*` borrados. `osint_db` sin filas nuevas en lo comprobado. `osint_db_test` truncada tras sembrar datos de prueba. Pueden quedar 2 volúmenes anónimos de Docker creados el 2026-12-26 a las 16:15 UTC, sin borrar. Se llamó 5 veces a `GET /raw-items/alerts/realtime`, que vacía su cola; ya estaba vacía. Una instancia temporal lanzó una ronda de scraping a medios públicos, guardada solo en su base temporal.

---

## 0-bis. Re-revisión 2026-12-24 (historial) (commit `22d0826`, CI verde en los 8 jobs)

**Veredicto: NO-GO.** Hay 1 Bloqueante y 3 Altas abiertas. Las Medias y Bajas quedan como lotes de corrección (sección 0.4). Esta re-revisión la ejecutaron cinco revisores en paralelo (`qa-funcional`, `security-auditor`, `connections-auditor`, `performance-auditor`, `release-engineer`). Ninguno modificó el repositorio. Sus evidencias están en `revision/<agente>/` del scratchpad.

### 0-bis.1 Bloqueantes y Altas

| ID (PR) | Agente | Severidad | Hallazgo | Corrige |
|---|---|---|---|---|
| PR-71 | REL-1 (+ CON-1) | Bloqueante | El perfil de producción no renderiza ni arranca. `docker-compose.prod.yml` exige `CORS_ORIGINS` y la raíz `.env` no lo define. Además `DB_PASSWORD` (5 caracteres) está en la lista de contraseñas por defecto, así que `validate_production()` lo bloquea. | Acción del usuario sobre `.env` raíz: `CORS_ORIGINS` y rotar `DB_PASSWORD` (24+ caracteres) con `ALTER USER` en `osint_db` existente |
| PR-72 | CON-2 | Alta | `ENV` por defecto es `development`. Sin el overlay de producción, `validate_production()` no valida nada y `/docs` queda expuesto. El comentario de `docker-compose.dev.yml:5` afirma lo contrario. | `release-engineer` (compose) y `pipeline-engineer` (`config.py`): default fail-closed o `ENV=production` en el base |
| PR-73 | REL-3 | Alta | `restore.sh` hace `DROP DATABASE` antes de validar el backup (`gzip -t`). Un backup corrupto deja la base vacía. La restauración no se ha probado contra una base real. | `release-engineer` (diff en sección 0.3) |
| PR-74 | PERF-2 | Alta | Un único proceso uvicorn: techo de unas 24 req/s en `/audit` y unas 10 en `/mapa/marcadores`. Confirma PR-32. | `pipeline-engineer` + `release-engineer` (separar pipeline de la API, luego varios workers) |

PR-09 sigue abierto como proceso, no como código: el valor de `ADMIN_PASSWORD` en el historial (`c0a47c1`) requiere rotación si llegó a usarse. Es una acción humana.

### 0-bis.2 Verificados en esta re-revisión

- **Acceso:** todas las rutas protegidas responden 401 sin token. Escrituras solo con rol (`require_write_role`), y los dos endpoints de archivos tienen control adicional. CORS no refleja orígenes ajenos.
- **Registro público:** cerrado por defecto (`PUBLIC_REGISTRATION_ENABLED=False`, 403 verificado). Queda como lote de validación (REL-9).
- **Dependencias:** `npm audit --omit=dev` en 0. `pip-audit` con 1 vulnerabilidad sin corrección en Pillow (SEC-7).
- **Pruebas:** backend `pytest` sin fallos ni cuelgues. Frontend `vitest` 473/473, `tsc -b` y `build` en verde, lint sin errores. Los 15 E2E pasan con red mockeada.
- **Carga:** 50 usuarios (2898 req) y 100 usuarios (5813 req), 0 fallos, p95 39 y 76 ms, con el rate limit desactivado (medición de PW-T03).
- **Conexiones:** Postgres, Redis, Kafka (grupos en Stable), WebSockets y relay Redis→API→WS funcionan en vivo. El proxy nginx de producción pasó las pruebas. `alembic upgrade head` y `alembic check` están limpios.
- **Imágenes:** backend (2.72 GB, uid 10001, torch CPU) y frontend (94 MB, uid 101, `nginx -t` OK) construyen y tienen healthcheck.

### 0-bis.3 Medias y Bajas por agente (acciones)

Los IDs son los de cada agente. Los que tengan impacto de producción necesitan un OK por archivo antes de aplicarse.

- **Seguridad** (`validate_production` y auth): SEC-1 `API_KEY` concede admin sin estar en la validación. SEC-2 refresh de 365 días y `JWT_SECRET` de baja entropía. SEC-3 `ADMIN_PASSWORD` sin longitud mínima. SEC-4 `/health` expone detalle de excepciones. SEC-5 handshake WebSocket sin rate limit. SEC-6 cualquier viewer lista y descarga adjuntos (decisión de producto). SEC-7 Pillow sin corrección.
- **Conexiones:** CON-3 topics `alerts` y `risk-results` sin crear y con auto-create activo. CON-4 `/health/ready` no mira Kafka, y el healthcheck del worker tampoco (confirma PR-64). CON-5 cliente Redis de `@cached` sin timeout. CON-6 Postgres sin `connect_timeout` ni `statement_timeout`. CON-7 fuentes OSINT con timeout de 20 s y sin reintentos. CON-8 Datacrim sin caché de respaldo. CON-9 `create_all` en arranque y Alembic fuera del despliegue (confirma PW-I04). CON-10 `alembic.ini` con credenciales por defecto literales. CON-11 8 variables sin documentar (confirma PR-41 en parte). CON-12 subred no fijada (confirma PR-60). CON-13 SUTRAN por HTTP (riesgo aceptado). CON-14 Google News 429. CON-15 dos WebSockets y reconexión fija en el frontend. CON-16 el stack en ejecución es de desarrollo.
- **Rendimiento:** PERF-1 `/health/live` sync y lento bajo carga. PERF-3 rate limit y token compartido bloquean la carga (confirma PR-54). PERF-4 Datacrim paga unos 5 s por ventana de 20 s (confirma PR-16). PERF-5 listados sin paginar (confirma PR-33; el backend ya acepta `limit` y el frontend no lo usa). PERF-6 `framer-motion` sin uso. PERF-7 sin ANALYZE ni índice compuesto en `cop_operational_tasks`. PERF-8 `/health` cae en el cupo anónimo de 60/min.
- **Release:** REL-2 `REDIS_URL` de `backend/.env` sin contraseña. REL-4 backups sin permisos restrictivos ni cifrado. REL-5 gzip de nginx sin `gzip_proxied`. REL-6 frontend publicado en `0.0.0.0` (confirma PR-53). REL-7 sin límites de memoria ni `stop_grace_period`. REL-8 subred no fijada (confirma PR-60). REL-10 CI sin `permissions` y con `sleep 30`. REL-11 actions en majors antiguos (confirma PR-66). REL-12 sin escaneo de imágenes (confirma PR-66). REL-13 ruff y mypy sin versión. REL-14 Dependabot sin docker ni actions. REL-15 imágenes base flotantes. REL-16 la imagen del backend incluye `tests/`, `loadtest/` y scripts de seed.
- **QA:** QA-1 mypy no arranca con la configuración por defecto y tiene 243 errores de tipado (con `--explicit-package-bases`). QA-2 `ruff check .` tiene 30 avisos fuera de `app/`. QA-3 Datacrim: 503 controlado, pero la primera llamada tarda unos 5 s. QA-4 13 avisos `exhaustive-deps` en el frontend.

### 0-bis.4 Lotes de corrección propuestos (requieren aprobación)

| Lote | Contenido | Toca producción | Quién |
|---|---|---|---|
| **A. Despliegue (Bloqueante)** | PR-71 (`.env` raíz), REL-2, PR-72 (ENV fail-closed) | Sí | Usuario (`.env`) + `release-engineer` (compose) + `pipeline-engineer` (config) |
| **B. Validación de producción** | SEC-1, SEC-2, SEC-3, REL-9 | Sí | `pipeline-engineer` |
| **C. Restauración** | PR-73 (validar antes del DROP), REL-4, prueba real de backup→restore en base temporal | Sí | `release-engineer` |
| **D. Rendimiento** | PR-74, PERF-1, PERF-3 (token por usuario de prueba), PERF-4 (negative TTL de Datacrim) | Sí | `pipeline-engineer` |
| **E. Conexiones** | CON-3, CON-4 (Kafka en health), CON-5, CON-6, CON-7, CON-8, CON-9 | Sí | `pipeline-engineer` + `release-engineer` |
| **F. Release** | REL-5 a REL-8, REL-10 a REL-16 | Sí | `release-engineer` (diffs) |
| **G. Calidad de código y tests** | QA-1, QA-2, QA-4, PERF-6, PERF-7 | No (salvo QA-1 config y PERF-7 migración) | `test-writer`, `frontend-cop-specialist` |
| **H. Decisiones de producto** | SEC-6 (adjuntos), CON-13 (SUTRAN HTTP), PERF-5 (paginación), CON-15 | No | Orquestador (usuario decide) |

El orden recomendado: A → B → C → D → E → F → G → H. Los lotes A, C y D son los que cambian el veredicto.

### 0-bis.5 Lo que no se verificó en esta re-revisión

- **PR-48, PR-49, PR-50, PR-29 y PR-52:** los revisores no los re-verificaron explícitamente. Se arrastran de la revisión del 2026-12-21 hasta que alguien los compruebe.
- **Caída real de Kafka y de Redis:** no se pararon contenedores. El comportamiento de CON-4 se dedujo de los logs del worker.
- **Perfil de producción en vivo:** el stack en ejecución es de desarrollo. La prueba de nginx de producción se hizo con un contenedor temporal, y el compose de prod no renderiza (PR-71).
- **G6 (pantallas con sesión real):** no recorrido en navegador.
- **Modelo de embeddings:** 12 tests opt-in fallan porque la descarga del modelo está incompleta (`HF_HUB_OFFLINE=1`). No se completó la descarga.

---

> Las secciones 1 a 7 son el informe del 2026-12-21 (`8168bf2`). Se conservan como historial; el estado vigente está en la sección 0.

## 1. Resumen ejecutivo

**Avance desde la primera revisión.** De los 47 hallazgos del 2026-12-19, 27 están cerrados y verificados. Siguen así:

- **Acceso:** ninguna escritura es accesible sin token ni con un `viewer`. Se probaron 50 escrituras: dan 401 sin token y 403 con viewer.
- **Imágenes:** las dos imágenes construyen y arrancan sanas. El backend corre sin root.
- **Pruebas:** la suite de backend es hermética (292 pasan, 0 fallan) y el frontend está en verde (464 tests, lint sin errores).
- **Pipeline:** Kafka consume sin rebalanceo.
- **Backups:** un ciclo completo de backup y restauración da md5 idéntico.
- **CI:** los últimos 5 runs están en verde.

**Por qué sigue en NO-GO.** Hay cuatro bloques de problemas:

1. **La pantalla de inicio se cae (Bloqueante, nuevo).** `/mapadelito` termina en "Algo salió mal". La caché de fuentes no distingue entre funciones del mismo módulo, así que `/datacrim/years` devuelve los datos de otra función y `/datacrim/update-info` da 500 (PR-48).
2. **Una ruta anónima congela toda la API (Bloqueante, nuevo).** `/sutran/rutas-alternas` responde 65,7 MB y su serialización bloquea el proceso entre 13 y 18 s por cada llamada. El frontend no la usa (PR-49).
3. **Seguridad de acceso y operación (Altas).**
   - El registro público da a cualquiera lectura de todos los datos (PR-51).
   - La contraseña del admin por defecto sigue versionada y se restablece en cada arranque (PR-09).
   - Los JWT del WebSocket quedan en los logs (PR-52).
   - No hay TLS ni HSTS (PR-53).
   - No existe un perfil de producción: el compose arranca con `ENV=development`, así que `validate_production()` nunca se ejecuta (PR-06).
4. **Funcionalidad y rendimiento (Altas).**
   - Los WebSockets solo transmiten pings: los eventos emitidos desde hilos se pierden (PR-50).
   - El asistente `/ai/query` sigue dando 500, ahora por una tabla inexistente (PR-29).
   - Un 429 en `/auth/check` cierra la sesión del analista, y el límite por IP lo comparten todos los usuarios detrás de un mismo NAT (PR-54).
   - Con 20 usuarios concurrentes el p95 sube a 1–7 s, porque todo corre en un solo proceso (PR-32).

**Diffs ya preparados.** El `release-engineer` dejó probados en contenedores temporales los diffs de nginx, de los dos Dockerfiles, del compose, de un `docker-compose.prod.yml` nuevo, de `ci.yml`, de `logging_config.py` y de `restore.sh`. Están en el scratchpad (`revision/release-engineer/proposed/`), sin aplicar.

---

## 2. Checklist GO / NO-GO

| # | Criterio | Estado | Evidencia |
|---|---|---|---|
| G1 | 0 Bloqueantes; Altas cerradas o aceptadas | **NO** | Tras el Lote 6: 0 Bloqueantes de código (PR-48 cerrado; PR-49 cerrado en código, falta el tope de memoria de Redis por diff). Quedan 6 Altas: PR-51, PR-09, PR-52, PR-53, PR-06, PR-32 |
| G2 | `pytest` completo en verde, sin cuelgues | **SÍ** | Tras el Lote 6: 326 passed, 19 skipped (opt-in HF/e2e), 0 failed, 21 s, contra `osint_db_test` y Redis db 15 con clave. `ruff check app/` sin errores |
| G3 | `vitest`, `tsc`, `eslint`, `build` en verde | **SÍ** | Tras el Lote 6: vitest 476/476 (44 archivos); `tsc -b` exit 0; eslint 0 errores, 13 avisos (`exhaustive-deps`, previos); build exit 0 |
| G4 | Playwright E2E en verde contra la app | **Parcial** | 15/15 con el backend mockeado (`page.route`) y el Chrome del sistema; sin navegadores de Playwright instalados; sin E2E contra el backend real |
| G5 | Ninguna ruta OpenAPI con 5xx | **Parcial** | Los 5xx conocidos están corregidos y verificados en vivo: `/datacrim/update-info` 200 (con `arcgis.available: false` si el INEI no responde), `POST /ai/query` 200, `/files/abc` 422, `/events/999999` y `/alerts/999999` 404, `/sutran/rutas-alternas` 401 sin token y 0,6 s por región. Con el ArcGIS del INEI caído, las rutas de Datacrim responden 503 a propósito (PR-16). El smoke completo de las 96 rutas no se re-ejecutó |
| G6 | Todas las pantallas sin errores | **NO (pendiente de verificar)** | Corregidas las causas: `/datacrim/years` ya no devuelve objetos (PR-48) y el store descarta lo que no sea año; `/auth/check` solo cierra sesión con 401/403 (PR-54). Falta el recorrido en navegador con sesión iniciada |
| G7 | Sin vulnerabilidades altas/críticas en dependencias | **SÍ** | `pip-audit -r requirements.txt`: no hay vulnerabilidades conocidas en 124 dependencias; `npm audit --omit=dev`: 0. No es reproducible mientras siga PR-44 |
| G8 | Sin credenciales por defecto; `validate_production()` efectivo | **NO** | Contraseña de admin por defecto (PR-09), registro abierto (PR-51), el compose no fija `ENV=production` (PR-06), `validate_production()` se puede eludir con `ENV=prod` (PR-27) |
| G9 | `alembic upgrade head` sobre base vacía | **SÍ** | En base temporal: `upgrade head` rc=0, `alembic check` sin operaciones pendientes, `downgrade base` + `upgrade head` OK (33 tablas). Falta `stamp head` en las bases existentes (PR-37) |
| G10 | CI sin `continue-on-error` en jobs críticos | **Parcial** | E2E y publicación ya son bloqueantes (PR-39). Quedan mypy, pip-audit, npm audit y los pasos de Alembic; los tres últimos ya pasan y se pueden endurecer (diff listo) |
| G11 | Imágenes construyen y arrancan con healthcheck OK | **SÍ** | Backend: build OK, `healthy`, uid 10001. Frontend: build OK (74,7 MB); nginx sirve el SPA, las cabeceras, 404 en `/api/metrics` y `/uploads/`, y proxy de `/api`, `/ws` y `/c2/ws` en una red temporal. Matices: la imagen del frontend no tiene HEALTHCHECK (PR-59) y el modelo de embeddings se descarga en runtime (PR-21) |
| G12 | p95 < 300 ms cacheado / < 3 s en frío; carga sin errores | **NO** | Con un cliente, casi todo bajo 300 ms, salvo dashboard (p95 381) y sismos (p95 311). Con 20 usuarios, p95 de 1 a 7 s y unos 24 RPS de techo (PR-32). PR-49 congela la API entre 13 y 18 s |

---

## 3. Hallazgos abiertos

### Avance del Lote 7 (2026-12-21, sin commit; pendientes PR-51, PR-09, PR-57, PR-68)

| ID | Estado | Corrección | Verificación |
|---|---|---|---|
| PR-27 | **Cerrado** | `ENV` se normaliza ("Production", " prod " → producción). Solo development/dev/local/test/testing se saltan la validación (fail closed). CORS con "*" en cualquier posición. Contraseñas numéricas comunes. `REDIS_URL` sin contraseña y `JWT_EXPIRATION_HOURS` > 24 son errores | `tests/core/test_config_production.py` (16 casos). Suite backend: 336 passed, 19 skipped |
| PR-57 (backend) | **Cerrado en backend** | Dashboard, mapa, sismos, CNAT, noticias, militares, bomberos, sutran, datacrim y `/ai` exigen sesión (`/ai` además rol analyst). Se elimina el montaje público `/uploads`. Aplicado en nginx con OK del usuario: `/api/docs`, `/api/redoc` y `/api/openapi.json` devuelven 404 (`frontend/nginx.conf`) | `tests/routes/test_public_surface.py`; en vivo: 401 sin token y `/uploads/*` 404 |
| PR-68 | **Cerrado** | Subir archivos exige rol analyst; `/ai` también (viewer → 403) | `tests/routes/test_public_surface.py`|
| PR-51 | **Cerrado (registro desactivado)** | `PUBLIC_REGISTRATION_ENABLED=false` por defecto: `POST /auth/register` responde 403. Las cuentas las crea un administrador con `POST /users`. Para reactivarlo hace falta cambiar la configuración de forma explícita | `test_public_registration_is_disabled_by_default`. En vivo: 403 |
| PR-09 | **Cerrado** (`backend/.env` rotado con OK del usuario; verificado: login admin 200 con la nueva, 401 con una incorrecta) | `.env.example` queda sin valor; `run.sh` genera una contraseña aleatoria al crear `backend/.env`; el test de login usa valores neutros. Ningún archivo versionado contiene ya el valor antiguo (`git grep`). El `backend/.env` local se rotó con OK del usuario (valor nuevo no registrado aquí) | `bash -n run.sh` OK; `LoginPage.test.tsx` 4/4; eslint OK |
| PR-55 | **Cerrado** | Mínimo 10 caracteres, letras y números, sin ser igual al usuario ni una contraseña común. Aplica al alta, a la edición y al cambio de contraseña (no al login) | `tests/core/test_password_policy.py`. En vivo: registro con "1" → 422, sin cuenta creada |
| PR-56 | **Cerrado** | El bloqueo por fallos de login dura una ventana desde el primer fallo, en Redis y en memoria (antes, bloque fijo que se liberaba a mitad de ventana) | `TestLoginLockoutWindow` en `tests/core/test_rate_limiter.py` |
| PR-10 | **Cerrado** | Los tokens llevan una huella del hash de contraseña (`pwd`). Al cambiarla, access y refresh anteriores dejan de valer; sin tabla ni migración | `tests/core/test_token_revocation.py`; `/auth/refresh` rechaza tokens viejos |

### Avance del Lote 6 (2026-12-21, sin commit)

| ID | Estado | Corrección | Verificación |
|---|---|---|---|
| PR-48 | **Cerrado** | La clave de `source_cached` incluye `módulo.función`. `fetchYears` descarta valores que no sean números | Test de colisión (`test_source_cache.py`) y de store (`useDelitoStore.test.ts`). En vivo, `/datacrim/update-info` ya no da 500 |
| PR-49 | **Cerrado** (incluye Redis `maxmemory` 256 MB, `volatile-lru`, aplicado con OK del usuario) | Requiere autenticación. Sin `region` devuelve solo los nombres; con `region` devuelve el GeoJSON de esa región, serializado en el hilo de la ruta. Región desconocida → 404. Se eliminó `fetch_regiones_rutas` (la unión de 19 regiones) | `test_sutran_rutas_alternas.py` (5 tests). En vivo: sin token 401, listado 343 B, Ancash 9,6 MB en 0,6 s (antes 65,7 MB y 13–18 s de API congelada) |
| PR-50 | **Cerrado (por tests)** | `WebSocketManager` guarda el loop principal (`bind_loop` en el lifespan y en cada `connect`) y `broadcast_sync` usa `run_coroutine_threadsafe` desde hilos o `create_task` desde el propio loop | 4 tests nuevos: emisión desde un hilo, desde el threadpool y desde el loop llegan al cliente. No se probó con una conexión real |
| PR-29 | **Cerrado** | `search_active_incidents` consulta `cop_incidents` (`location_text`, estados de cierre `cerrado`/`descartado`) y, si falla, sigue sin incidentes en vez de dar 500 | `test_ai_query.py` contra `osint_db_test`. En vivo `POST /ai/query` 200 |
| PR-54 | **Cerrado** | Front: `checkAuth` cierra sesión solo con 401/403; con 429, 5xx o sin red conserva la sesión. Back: cupo por usuario autenticado (`user:<sub>`; 120/min general, 60/min fuentes externas); los anónimos siguen por IP; `/health/live` y `/health/ready` fuera del limitador | 7 casos en `useAuthStore.test.ts`, 4 en `test_rate_limit_subject.py`. En vivo, 70 `/health/ready` seguidos → todos 200 |
| PR-61 | **Cerrado** | `file_id: uuid.UUID` en GET y descarga; 404 explícito en `/events/{id}` y `/alerts/{id}` | Tests de 422/404. En vivo: 422, 404, 404 |
| PR-16 (resto) | **Cerrado** | Los helpers de ArcGIS respetan el cortacircuitos y lanzan `SourceUnavailable` ante caída. Las rutas de Datacrim que consultan ArcGIS responden 503, salvo `update-info`, que responde 200 con `arcgis.available: false` y conserva los datos de SIDPOL | 12 tests nuevos en `test_datacrim_resilience.py`. En vivo, con el INEI caído: `/years` 503 en 55 ms (con caché negativa) |
| PR-15 (resto) | **Cerrado** | Semilla: `vias_sutran` pasa a `circle_marker` y `noticias` queda sin endpoint (no trae coordenadas). Las bases ya sembradas se corrigen una vez por proceso, solo si conservan el valor viejo. Front: una capa de líneas o polígonos dibuja como círculos los ítems que son puntos, y un `geometry` inválido ya no vacía la capa | `test_cop_legacy_layers.py`, `layerFeatures.test.ts`. En vivo, `/c2/layers` muestra `vias_sutran` como `circle_marker` y SUTRAN entrega 54 puntos |

Columnas: ID, hallazgo con evidencia principal, hallazgos de origen de los agentes, si toca producción y quién corrige.

### Bloqueantes

| ID | Hallazgo | Origen | Prod. | Corrige |
|---|---|---|---|---|
| PR-48 | **Caída de la pantalla de inicio `/mapadelito` por colisión de claves de caché.** `source_cached` (`core/source_cache.py:269-281`) arma la clave con el namespace y los argumentos, sin el nombre de la función. `get_available_years()` y `fetch_multi_year_totals()` (`datacrim_service.py:381,446`) comparten la clave. Resultados: `/datacrim/years` devuelve objetos `{year,total,crime_types}` (4312 B, igual que `/multi-year-totals`); `/datacrim/update-info` da 500 (`TypeError: '>' not supported between instances of 'dict' and 'dict'`); en Chrome aparece `Objects are not valid as a React child` (`DelitoUnificadoPage.tsx:130`), en 2 de 2 recorridos. Reproducido en aislamiento. Introducido con la caché de PR-16/PR-18 | QA-1, QA-2, CON-1 | no | pipeline-engineer + test-writer |
| PR-49 | **`/sutran/rutas-alternas` anónima congela toda la API.** Responde 65 751 064 B (20,2 MB con gzip): 62,4 s en frío y 18,5 s en caliente. `fastapi.serialization` tarda entre 7,3 y 16,5 s en el loop. `/health/live` tardó 12,8 s durante una sola petición, y `/c2/kpis` y `/bomberos/incidents` pasaron a 17,8 s cuando otro cliente la llamó. El router no exige auth (`routes/sutran.py:9,146`). Redis guarda 70 MB stale más la copia fresca, sin `maxmemory`. El frontend no usa la ruta | PERF-1, QA-6 | sí (Redis) | pipeline-engineer + release-engineer (diff) |

### Altas

| ID | Hallazgo | Origen | Prod. | Corrige |
|---|---|---|---|---|
| PR-50 | **Los WebSockets solo transmiten pings.** `broadcast_sync` (`websocket_manager.py:47-54`) sale si no hay un loop en ejecución, y todos sus llamadores corren en hilos: `risk_engine/engine.py:150`, `c2_enhanced.py:313,404` y `cop_service.py:132`. En la sonda, la emisión desde un hilo o el threadpool llega como `[]` y la emisión desde el loop sí llega. En 100 s de conexión real solo llegaron pings. Alertas e incidentes nunca llegan en vivo | CON-2 | no | pipeline-engineer |
| PR-51 | **Cerrado y verificado (Lote 7).** `PUBLIC_REGISTRATION_ENABLED=False` por defecto; `POST /auth/register` en vivo responde 403. Antes: **Registro público abierto.** `POST /auth/register` (`routes/auth.py:25-65`) no tiene interruptor: crea un `viewer` que abre `/ws` y `/c2/ws` y lee todos los GET autenticados (incidentes, evidencias, datos personales). nginx lo reenvía. El auto-ascenso a admin (PR-01) sí está cerrado. **Requiere decisión** (desactivarlo, o cuentas inactivas hasta aprobación) | SEC-1 | no | orquestador |
| PR-09 | **Cerrado (Lote 7).** `.env.example` deja `ADMIN_PASSWORD` vacío y `run.sh` genera una aleatoria; la contraseña viva se rotó y se verificó login. Antes: **Contraseña del admin por defecto.** El valor vivo de `backend/.env` coincide con el versionado en `backend/.env.example:52`, `run.sh:71` y `LoginPage.test.tsx:37,40` (comparado sin imprimirlo). `main.py:62-66` lo restablece en cada arranque y `validate_production()` lo acepta | SEC-4 | sí (`.env*`, `run.sh`) | release-engineer (diff) + orquestador |
| PR-52 | **Cerrado en código y verificado** (`nginx.conf` y `logging_config.py` aplicados; ver 19 §80). Antes: **JWT del WebSocket en los logs.** `frontend/nginx.conf`: `location /c2/ws` no tiene `access_log off` (solo `/ws` lo tiene), y `uvicorn.error` registra `"WebSocket /ws?token=…"`. Verificado en contenedores temporales: 3 líneas con token en el backend y 1 en nginx. Diff listo (`nginx.diff` + `logging_config.diff`), con el que quedan 0 líneas con token | REL-1, CON-5, SEC-7 | sí | release-engineer (diff) |
| PR-53 | **Sin TLS ni HSTS en la ruta pública.** `nginx.conf` solo tiene `listen 3000`, el compose publica `0.0.0.0:3000` y no se envía `Strict-Transport-Security`. **Requiere decisión:** terminador TLS externo (publicar solo en 127.0.0.1) o TLS en este nginx | REL-6 | sí | orquestador (decisión) → release-engineer |
| PR-06 | **Sin perfil de producción** (resto del hallazgo anterior). `docker compose -f docker-compose.yml config` renderiza `ENV: development` (viene de `backend/.env`), así que `validate_production()`, el log JSON y HSTS/CSP del backend nunca se activan. No hay `deploy.resources` y Kafka sigue en PLAINTEXT. Ya cerrado: exposición en 127.0.0.1, contraseñas obligatorias de Postgres y Redis, pgvector, restart. Diff listo: `docker-compose.prod.yml` (sin puertos internos, `ENV=production`, límites, solo el listener interno de Kafka). **Decisión:** Kafka SASL o aceptar el riesgo en red interna | REL-10, CON-11 | sí | release-engineer (diff); SASL: pipeline-engineer |
| PR-29 | **`POST /ai/query` sigue dando 500 (regresión).** El CAST del vector está aplicado (`rag_service.py:76,79`), pero `search_active_incidents` (`:176-186`) consulta `FROM incidents` con `priority` y `location_name`. La tabla real es `cop_incidents`, sin `priority` y con `location_text`. Log: `UndefinedTable: relation "incidents" does not exist`. Primera llamada en 29 s porque descarga el modelo. Ningún test cubre la ruta | QA-3 | no | pipeline-engineer + test-writer |
| PR-54 | **La sesión se cierra ante un 429 o 5xx, y el límite es por IP compartida.** `useAuthStore.ts:105-108` borra los tokens con cualquier respuesta `!ok` de `/auth/check`, que se llama en cada navegación (`ProtectedRoute.tsx:18`). En el recorrido, dos 429 sacaron al usuario de 7 pantallas. Los límites son por IP: `default` 60/min, que incluye `/health*` y `/auth/check`, y `external_data` 20/min para todas las fuentes (`rate_limiter.py:135-136,189-191`). Detrás de un NAT institucional todos comparten el cupo, y los 429 de las fuentes se tragan en silencio y dejan pantallas vacías | QA-5, CON-6 | no | frontend-cop-specialist + pipeline-engineer |
| PR-32 | **Un solo proceso: no escala.** Con 20 usuarios y una IP por usuario detrás de nginx: 727 peticiones, 0 errores, p95 global 1208 ms y `/sismos/reportes` con p95 de 7 s; techo de unos 24 RPS. No se pueden añadir `--workers` porque el pipeline y APScheduler viven en el lifespan de la API (`main.py:72-98`) | PERF-3, REL-15 | sí | pipeline-engineer + release-engineer |

### Medias

| ID | Hallazgo | Origen | Prod. |
|---|---|---|---|
| PR-27 | **`validate_production()` se puede eludir (regresión).** Con `ENV='prod'` o `'Production'` se salta entera. Además acepta CORS `'*,http://a'` (con `allow_credentials=True`), admin `'123456'` y `JWT_EXPIRATION_HOURS=8760`, y no comprueba la contraseña de Redis. Lo que sí rechaza: JWT vacío o de 31 caracteres, contraseña de BD `osint` y admin `Admin`. El log de la contraseña de BD está corregido | SEC-5 | no |
| PR-10 | **Tokens sin revocación (parcial).** Tras cambiar la contraseña, el access y el refresh viejos siguen siendo válidos. Access de 24 h, refresh de 7 días, sin `jti`/`iat` ni logout. Ya cerrado: refresh como Bearer → 401, y token de un usuario borrado → 401 | SEC-3 | no |
| PR-55 | **Sin política de contraseñas ni validación.** Un registro con usuario `""`, email `"x"` y contraseña `""` devuelve 200, y `PUT /auth/me/password` acepta `"1"` (`schemas/user.py:8-10,116-118`) | SEC-2 | no |
| PR-56 | **Bloqueo anti fuerza bruta en ventana fija.** Usa un bloque fijo de 15 min (`rate_limiter.py:86-87`): tres fallos a las 11:14:45 y login correcto a las 11:15:48 → 200. Cuenta solo por usuario+IP, y con un usuario inexistente se salta bcrypt. El fallo original de PR-13 sí está cerrado | SEC-6 | no |
| PR-57 | **Documentación y lecturas públicas.** Tras nginx, `/api/docs`, `/api/openapi.json` (229 KB) y `/api/redoc` responden 200 sin auth. En el backend son anónimos `/dashboard/resumen`, `/mapa/marcadores` y los routers de fuentes, y `main.py` sigue montando `/uploads`. Ya cerrado: nginx bloquea `/api/metrics` y `/uploads/` (PR-28) | REL-2, SEC-10 | sí (nginx) |
| PR-58 | **nginx no tolera un backend caído ni recreado.** Sin backend sale con `Exited (1)`: `host not found in upstream "backend:8000"`. El `upstream` estático fija la IP al arrancar. Diff listo (`resolver 127.0.0.11` + variable), verificado | REL-3 | sí |
| PR-59 | **Imagen del frontend.** Usa `nginx:1.27-alpine`, una rama sin soporte; el master corre como root y no hay HEALTHCHECK. Diff listo: `nginx-unprivileged:1.30-alpine` + `HEALTHCHECK`, verificado `healthy` con uid 101 | REL-7 | sí |
| PR-21 | **Imagen del backend (parcial).** Sin multi-stage: 3,01 GB con 363 MB de compiladores. El modelo de embeddings se descarga en runtime (21 s, 88 MB fuera de volumen; falla sin internet), y `--mount=type=cache` con `--no-cache-dir` no aprovecha la caché. Diff listo y verificado: 2,72 GB, sin gcc, el modelo carga offline en 11,9 s. Ya cerrado: usuario no root y healthcheck | REL-8, QA-8 | sí |
| PR-60 | **Compose incompleto.** Kafka, Zookeeper y el frontend no tienen healthcheck; `depends_on` usa `service_started`; Kafka y ZK no tienen volumen (los topics se pierden al recrear); no hay rotación de logs; la subred no está fijada y hoy cae en 172.16/12 por casualidad, que es lo que exige `--forwarded-allow-ips`. Diff listo, validado con `config` y con los comandos de healthcheck ejecutados en los contenedores vivos | REL-9, CON-13 | sí |
| PR-39 | **CI (parcial).** pip-audit, npm audit y Alembic ya pasan; sus `continue-on-error` se pueden quitar. `cd-publish-images` publica `:latest` sin esperar a E2E, integración ni migraciones (`needs: [backend-test, frontend-lint]`). Diff listo: solo quedaría mypy no bloqueante (218 errores) | REL-11 | sí |
| PR-38 | **Backups (parcial).** El ciclo completo funciona: md5 idéntico y conteo de filas igual. Pero `restore.sh:127` devuelve 0 con SQL roto (no usa `ON_ERROR_STOP`), `/backups` no está montado en el backend y la restauración borra la base destino antes de restaurar. Diff listo y verificado (dump roto → exit 3) | REL-13 | sí |
| PR-37 | **Stamp aplicado (sección 90): `osint_db` en `fd8e2c1a4b5f`, con respaldo y restauración verificada.** Pendiente: `upgrade head` de PR-47. Antes: **Stamp de Alembic pendiente.** `osint_db` no tiene `alembic_version`; su esquema es idéntico al de `create_all`. Procedimiento validado en una copia: backup, `alembic stamp head`, `alembic check`. Las migraciones no crean la extensión `vector` y `main.py:37` traga el error con `except: pass` | REL-14, CON-8 | sí (procedimiento) |
| PR-11 | **IP real tras el proxy (parcial).** Detrás de nginx cada cliente ya tiene su propio cupo. Pero `$proxy_add_x_forwarded_for` permite falsear la IP si el origen está en 172.16/12, lo que evade el rate limit, incluido el de login, y falsea la auditoría. El WS no envía XFF. Corrección: `X-Forwarded-For $remote_addr` en nginx | PERF-2, REL-4 | sí |
| PR-61 | **500 en lugar de 404/422.** `GET /files/{id}` y su descarga con un id no UUID (`files.py:83,101` declaran `str`), y `GET /events/999999` y `/alerts/999999` (`ResponseValidationError`; `events.py:107-109`, `alerts.py:61-63`). Incluye el resto de PR-45 | QA-4 | no |
| PR-16 | **Datacrim sin ArcGIS (resto).** heatmap y aggregated responden 503 en 0,02 s, que es lo correcto. Pero `year-totals`, `layer-count`, `provinces` y `districts` devuelven 200 con ceros o vacíos tras 5–15 s: `_fetch_layer_count` traga el error y `_fetch_layer_page` y `_fetch_unique_values` no usan el cortacircuitos | CON-4, QA-7, PERF-9 | no |
| PR-15 | **Capas COP vacías (resto).** Ya no hay `/api/api`, y sismos, CNAT, bomberos y SUTRAN traen coordenadas. Pero `noticias` (67 items, 0 con coordenadas, y un 307 que perdería `/api` tras nginx) y `vias_sutran` (tipo polyline con datos de puntos) no pintan nada, y los errores se tragan (`catch → []`) | CON-3 | no |
| PR-36 | **Feeds RSS (parcial).** 10 de 12 feeds siguen rotos: 7 dan 404, 2 devuelven HTML y 1 da 403. El timeout ya está corregido | CON-9 | no |
| PR-62 | **Kafka sin tolerancia a mensajes corruptos.** Un mensaje que no sea JSON hace fallar el `value_deserializer` dentro del bucle (`kafka_consumer.py:10-12,31`), y el consumidor reconecta y relee el mismo offset sin fin. No hay DLQ. Verificado solo por código; un JSON válido pero mal formado sí se descarta bien | CON-10 | no |
| PR-41 | **Variables de entorno.** 21 variables de `config.py` no están documentadas. El `.env.example` de la raíz define `JWT_SECRET`, `ADMIN_*` y `CORS_ORIGINS`, pero el compose no se los pasa al backend. `backend/.env.example:29` tiene `REDIS_URL` sin la clave que Redis ya exige | CON-7 | sí (docs de despliegue) |
| PR-33 | **Parcial: backend con `limit`/`skip` opcionales (sección 86); pendiente que el frontend los use.** Respuestas sin paginar. `/militares/` 861 KB, `/sismos/reportes` 631 KB, `/mapa/marcadores` 284 KB; ninguno acepta `limit`/`skip` | PERF-4 | no |
| PR-63 | **Los GET escriben en la BD.** Hacen upsert fila por fila (N+1) en `militares.py:40-60` y `external_event_service.py:40-45`: `external_events.n_tup_upd` pasó de 1607 a 3746 solo con GET anónimos, con picos de 2,7 s | PERF-5 | no |
| PR-43 | **Sin retención ni purga de datos personales** (`audit_logs`, `raw_items`). La revisión legal es PW-S02 | SEC-13 | no |
| PR-64 | **Health y observabilidad.** `/health` crea un `KafkaAdminClient` y un cliente Redis por llamada (~340 ms en reposo y 62 conexiones nuevas en 30 min) y comparte la cubeta del rate limit. `/health/ready` ignora Kafka. Los logs de uvicorn salen en texto plano. En desarrollo, el DEBUG de httpcore generó más de 1 millón de líneas en 40 min | PERF-8, CON-13, REL-15, QA-8 | no |

### Bajas

| ID | Hallazgo | Origen |
|---|---|---|
| PR-65 | **Proxy y cabeceras de nginx.** `Host` sin puerto (las redirecciones lo pierden), HTTP/1.0 hacia el upstream, cabeceras de seguridad duplicadas en `/api` (`X-Frame-Options` DENY y SAMEORIGIN), `index.html` cacheable, `/assets/` pierde CSP/XFO/Referrer-Policy, `connect-src ws: wss:` abierto y sin `Permissions-Policy`. Diff listo | REL-4, REL-5, SEC-11 |
| PR-66 | **CI.** Actions con Node 20 deprecado y sin fijar por SHA, sin escaneo de imágenes, `ruff`/`mypy` sin versión fija; `ruff check .` da 31 errores fuera de `app/` | REL-12, QA-11 |
| PR-67 | **Tokens y `style_config`.** Access y refresh en `localStorage` (`useAuthStore.ts:119-120`), mitigado por la CSP; `style_config` sin esquema en el backend (`schemas/cop.py:137,148,160`). El frontend ya es seguro (PR-08 cerrado) | SEC-8, SEC-9 |
| PR-68 | **Permisos de `viewer`.** Un `viewer` puede subir archivos y llamar a `/ai` (`files.py:24`, `ai.py:27,45`) | SEC-12 |
| PR-69 | **Varios.** `/bomberos/incidents/{id}` inexistente devuelve 200 con `{"error":…}`; `RATE_LIMIT_ENABLED` no tiene efecto; `datacrim.service.ts` sin uso y llamando a una ruta inexistente; `toLocaleString()` sin locale en 6 sitios cosméticos; timeouts de fuentes de 20 s; ingesta automática desactivada por defecto (decisión de despliegue) | QA-9, QA-10, CON-12, CON-14, CON-15 |
| PR-70 | **Trabajo síncrono en el loop.** `get_current_user` es `async` con consultas síncronas, y el middleware usa Redis síncrono. Inferido por código, sin medición propia | PERF-7 |
| PR-44 | **Dependencias sin fijar.** 38 de 45 dependencias con `>=`, y torch sin versión en el Dockerfile. `pip install -r` hoy difiere del venv local en 6 paquetes | SEC-14, QA |
| PR-47 | **Cerrado: índices aplicados en osint_db (sección 91) y `recharts` eliminado (sección 89). Pendiente: Google Fonts, decisión de tipografía.** Previo: **Cerrado en código (Lote 9, sección 85): 10 índices eliminados por migración, pendiente de aplicar en `osint_db` tras PR-37.** Índices y recursos externos. 9 índices `ix_*_id` duplican la PK, más 4 redundantes por prefijo; Google Fonts externo; `recharts` sin uso | PERF-6 |

---

## 4. Estado verificado de los hallazgos de la primera revisión

| Estado | PR |
|---|---|
| **Cerrados y verificados** | PR-01, PR-02, PR-03, PR-04, PR-05, PR-07, PR-08 (XSS; residual en PR-67), PR-12 (por código), PR-13, PR-14, PR-17 (por decisión: HTTP), PR-18, PR-19, PR-20 (resto en PR-69), PR-22 (por configuración), PR-23, PR-24 (por código y test), PR-25, PR-26 (caché de assets; resto en PR-52, PR-53 y PR-58), PR-28 (nginx; resto en PR-57), PR-30, PR-31, PR-34, PR-35 (por código y test), PR-40, PR-45 (DELETE; resto en PR-61), PR-46 |
| **Parciales** (siguen en la sección 3) | PR-06, PR-10, PR-11, PR-15, PR-16, PR-21, PR-36, PR-38, PR-39 |
| **Regresiones** (siguen en la sección 3) | PR-27 (`ENV` se puede eludir), PR-29 (500 por otra causa) |
| **Abiertos sin cambios** | PR-09, PR-32, PR-33, PR-37, PR-41, PR-43, PR-44, PR-47 |
| **Cerrados por otro ID** | PR-42: `type` e `is_active` ya se comprueban; el token en la query y en los logs sigue en PR-52 |

Lo que sigue bien:

- **Event loop:** todas las rutas son `def`. El bloqueo medido es el de PR-49, por serialización.
- **Bundle:** el chunk mayor es de 266 KB, y las 15 páginas usan `React.lazy`.
- **TLS de las fuentes:** ninguna fuente usa `verify=False`.
- **Secretos:** no hay ninguno versionado. El git grep de patrones de claves sale vacío y `.env` no está en el historial.
- **Kafka:** si cae, la app degrada sin caerse.
- **Bandit `-ll`:** un solo resultado, que es un falso positivo.

---

## 5. Lotes de corrección propuestos

Cada lote se ejecuta con `/revision-produccion corregir <lote>` tras su aprobación, y cada hallazgo se verifica antes de pasar al siguiente. Los lotes 1 a 5 de la primera revisión ya están aplicados (secciones 54–77 de `19_CHANGES_APPLIED.md`).

| Lote | Contenido | Toca producción | Motivo |
|---|---|---|---|
| **6. Bloqueantes y funcionalidad** | PR-48, PR-49, PR-50, PR-29, PR-54, PR-61, PR-16 (resto), PR-15 (resto) | solo `maxmemory` de Redis (diff) | Pantalla de inicio, API congelada, eventos en vivo, RAG y sesión estable. Cierra G5 y G6 |
| **7. Seguridad (código)** | PR-51 (con decisión), PR-09, PR-27, PR-10, PR-55, PR-56, PR-57 (backend), PR-68 | `.env.example` y `run.sh` (PR-09) | Acceso, credenciales y validación de producción. Cierra G8 |
| **8. Despliegue** (diffs ya preparados) | PR-52, PR-06 (`docker-compose.prod.yml`), PR-53 (decisión TLS), PR-58, PR-59, PR-65, PR-11, PR-21, PR-60, PR-39, PR-38, PR-37 (procedimiento) | **sí**, diff por archivo con tu OK | Perfil de producción real, logs sin tokens, imágenes finales y CI. Cierra G10 |
| **9. Rendimiento y resto** | PR-32 (pipeline en worker), PR-33, PR-63, PR-64, PR-62, PR-36, PR-41, PR-43, PR-44, PR-47, PR-66, PR-67, PR-69, PR-70 | parcial | Cierra G12 y la deuda |

**Decisiones pendientes del usuario:**

1. **Registro público (PR-51):** desactivarlo, o dejar las cuentas nuevas inactivas hasta aprobarlas.
2. **TLS (PR-53):** terminador externo, o TLS en el nginx del frontend.
3. **Kafka (PR-06):** SASL, o aceptar PLAINTEXT en una red interna sin puertos publicados.
4. **Workers (PR-32):** separar el pipeline y el scheduler en un servicio `worker`.
5. **Retención de datos personales (PR-43):** plazos (ligado a PW-S02).
6. **Ingesta automática:** si se activa en producción (PR-69).

---

## 6. Datos creados durante la revisión

| Dato | Creado por | Estado |
|---|---|---|
| Usuarios `viewer` ids 4 (`qa_security_rev2`) y 5 (usuario vacío, evidencia de PR-55) | security-auditor | **Borrados** (`DELETE /users/{id}` → 200) |
| Entradas `register`/`login`/`login_failed` en `audit_logs` | security-auditor | Se dejan (son trazas de auditoría) |
| 1 mensaje sonda en el topic `raw-items` (offset 0), descartado en NLP sin escribir en la BD | connections-auditor | Queda hasta que venza la retención de Kafka |
| Bases temporales `osint_rev2_tmp`, `osint_rev2_src`, `osint_rev2_restore` y `osint_rev2_mig` | connections-auditor, release-engineer | **Borradas**; quedan `postgres`, `osint_db` y `osint_db_test` |
| Imágenes, contenedores y redes `rev2_*` | release-engineer | **Borrados**; la caché de BuildKit sigue en disco |
| Redis db 14 vaciada entera (caché regenerable `srccache:*` y un contador) | release-engineer | Caché regenerable; el stack principal usa la db 0 |
| Unas 2100 actualizaciones en `external_events` provocadas por los GET (ver PR-63) | performance-auditor | Datos reales de las fuentes, sin acción |
| Pendiente de la primera revisión: usuario `qa_viewer_revision` (id 2) y 10 filas demo en `raw_items` (ids 1–10) | revisión 2026-12-19 | Siguen pendientes de limpieza con tu aprobación |

---

## 7. No verificado

- **`ENV=production` de punta a punta en un contenedor:** exige credenciales de admin y la regla prohíbe crear admins. `validate_production()` sí se probó por separado.
- **E2E contra el backend real**, y navegadores de Playwright: no están instalados.
- **nginx con el stack completo de compose:** solo en contenedores temporales; `:3000` es Vite. Tampoco se probó una subida real de más de 1 MB.
- **Rutas con datos reales:** la base no tiene eventos, incidentes, SITREP, grupos de correlación ni adjuntos.
- **PR-12 y PR-24 en vivo:** no se tumbaron Redis ni Postgres.
- **PR-62 en vivo:** inyectar JSON inválido habría detenido el pipeline.
- **Comportamiento de XFF en un host Linux real**, con iptables.
- **Tests de HuggingFace con el modelo real:** no hay modelo en caché.
- **Arranque en frío real del backend:** no se permitía reiniciar contenedores.
- **Rendimiento con volumen de datos real** (`events` está vacía) y de los WebSockets.
- **Tiempos orientativos:** los cinco agentes compartían el backend y el cupo de rate limit de 127.0.0.1.

## 10. Lote K: cerrar G5 y los criterios parciales (código y despliegue hechos, 2026-12-26)

Preparado el 2026-12-26 a partir de la lectura del código y de una comprobación en vivo. **Aplicados en código:** PR-89 (esquema `IncidentTimelineEntry.id` como UUID, pruebas en `tests/routes/test_c2_timeline.py`) y PR-84 (`ENV=""` como producción, `JWT_ALGORITHM` HMAC y contraseña de Redis de 16 caracteres o más, pruebas en `tests/core/test_config_pr84.py`). Suite backend 470 passed, 19 skipped. **Pendiente:** desplegar (reconstruir la imagen), G6, G10, G11 y G4.

| Criterio | Qué falta | Propuesta | Toca producción | Verificación |
|---|---|---|---|---|
| G5 (500) | `GET /c2/incidents/{id}/timeline`: el esquema `IncidentTimelineEntry.id` es `str` y el modelo guarda UUID. Con cualquier actualización da 500 (PR-89). Confirmado con Pydantic: `ValidationError` por `UUID` frente a `str` | Cambiar `id` a `uuid.UUID` en `app/schemas/c2_enhanced.py` y añadir prueba con una actualización real | no | Prueba de ruta con incidente y actualización en `osint_db_test` |
| G5 (500) | `GET /files` y subida: PR-80 ya está en código (`download_url` en el modelo y en `FileOut`) desde `e8675d5` | Nada que cambiar. Falta prueba con datos | no | Prueba de listado con un archivo subido |
| G8 | `validate_production()` (PR-84): `ENV=""` cuenta como desarrollo, acepta contraseñas de admin comunes, clave de Redis `x`, `DATABASE_URL` sin contraseña y `JWT_ALGORITHM=none` | Endurecer `app/core/config.py` y probar cada caso | no | Tests de configuración en el perfil de producción |
| G6 | Pantallas sin errores de consola: solo hay recorrido de carga (15 pruebas E2E con API simulada) | Recorrido manual de cada pantalla en el stack de producción, con sesión real | no | Registro de consola por pantalla |
| G10 | `mypy` y `pip-audit` con `continue-on-error`; PR-93 | Cambiar `.github/workflows/ci.yml`. Requiere tu OK por cambio | **sí** | Ejecución del workflow |
| G11 | Primer arranque sobre base vacía con 2 workers: corregido en código (PR-78) pero sin verificación en pila limpia | Prueba en instancia aislada, sin tocar `osint_db` | no | `docker compose up` sobre volumen vacío |
| G4 | Playwright simula toda la API (`page.route`), no es prueba de integración | Aceptar como limitación o añadir una prueba con backend real | no | Decisión tuya |

**Documentación a corregir en la misma pasada:** la tabla de cabecera (línea 10) y el resumen (línea 18) siguen diciendo NO-GO por G12, y el texto del lote J dice "sin commit" aunque está en `19961b9`. Hay que sincronizarlos con esta sección.

**No incluido:** PR-94 (backups), PR-95 (CVE de imágenes de infraestructura) y PR-91 (`stamp head`) son decisiones o acciones humanas o de producción. Se reportan y no se corrigen sin tu OK.

## 11. Veredicto registrado: GO con condiciones (2026-12-26)

Decisión del responsable de la plataforma tras revisar las condiciones de la sección 10 y la cabecera. Condiciones abiertas que el veredicto acepta:

- **G12:** excepción documentada. Datacrim no sirve datos si ArcGIS no responde y no hay snapshot. El módulo está oculto en la interfaz (`DATACRIM_ENABLED=false`) hasta restablecer la fuente. Pendiente: generar el snapshot y probarlo con la fuente caída.
- **G5:** corregido en código y desplegado (commit `3a3518a`). Pendiente de prueba con datos reales en la pila de producción.
- **G4, G6, G10, G11:** parciales. G10 requiere aprobación caso por caso porque toca `.github/workflows/ci.yml`.
- **Medias y Bajas:** abiertas. PR-91 (`stamp head`), PR-94 (backups) y PR-95 (CVE de imágenes de infraestructura) requieren acción o decisión humana.

