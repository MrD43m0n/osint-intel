---
name: revision-produccion
description: Orquestador de revisión de salida a producción de osint-intel. Invocar con "/revision-produccion" (fases 0-2: revisar y emitir informe) o "/revision-produccion corregir [lote]" (fase 3: corregir un lote aprobado y re-verificar). Revisa funcionamiento, seguridad, conexiones y rendimiento con agentes especializados, consolida un informe con veredicto GO/NO-GO en docs/audit/22_PRODUCTION_READINESS.md y corrige por lotes solo con aprobación del usuario.
---

# /revision-produccion [corregir <lote>]

Objetivo: llevar osint-intel a producción sin errores, seguro, con todas sus conexiones funcionando y rápido. A diferencia de `ronda-mejora` (que avanza el backlog ya conocido), esta skill **descubre** problemas con evidencia, emite un veredicto y gestiona su corrección.

## Reglas generales
- **Fases 0–2 no editan código ni configuración**: solo leen, ejecutan pruebas y miden. Lo único que se escribe es documentación en `docs/audit/`.
- **Nunca inventar resultados**: cada hallazgo y cada criterio GO/NO-GO cita el comando ejecutado y su salida real. Si algo no se pudo ejecutar, se dice "no verificado" y por qué.
- **No confiar en la documentación previa** (`EVALUACION_ISO25010.md`, `docs/audit/*`): re-verificar contra el código actual.
- **Producción** (`docker-compose*.yml`, `*/Dockerfile`, `frontend/nginx.conf`, `.github/workflows/*`, `backend/.env*`): solo se proponen diffs; se aplican uno por uno con OK explícito del usuario en el chat.
- No tratar `PW-S01`, `PW-S02`, `PW-S04` como tareas de código; solo reportarlos.
- No imprimir valores de secretos (reportar "secreto en `archivo:línea`").
- Comandos que puedan colgarse: siempre con timeout (`pytest --timeout 60`, `timeout` en scripts). Procesos largos en segundo plano.

## Formato único de hallazgo (lo devuelve cada agente)
```
### <AGENTE>-<n>: <título corto>
- Categoría: funcional | seguridad | conexiones | rendimiento | release
- Severidad: Bloqueante | Alta | Media | Baja
- Evidencia: `archivo:línea` + comando ejecutado + extracto de salida real
- Impacto: qué se rompe o arriesga en producción
- Corrección propuesta: concreta (diff resumido si es corto)
- Archivos: lista
- Toca producción: sí | no
- Corrige: pipeline-engineer | frontend-cop-specialist | test-writer | orquestador | release-engineer (diff)
- Estado conocido: nuevo | confirma <ID> | descarta <ID>
```
Severidad: **Bloqueante** = impide desplegar o expone datos/acceso; **Alta** = falla funcional visible, riesgo de seguridad explotable o degradación grave; **Media** = defecto con workaround o deuda que afecta operación; **Baja** = mejora.

## Fase 0 — Preflight
1. Registrar commit (`git rev-parse --short HEAD`), rama y `git status`.
2. Versiones: Python, Node, `pip show fastapi sqlalchemy`, `npm ls react vite --depth=0`.
3. Estado de infraestructura: `docker compose ps` (db, redis, zookeeper, kafka). Si no están arriba: `docker compose up -d db redis zookeeper kafka` (esto no modifica archivos).
4. Backend en `:8001` (`/health`) y frontend en `:3000`. Si no corren, levantarlos como en el entorno local del proyecto (variables `ENV=development`, `DATABASE_URL=postgresql+psycopg2://…` si el driver por defecto falla) y anotar cualquier ajuste necesario como hallazgo.
5. Obtener un token de prueba con las credenciales del admin local de `backend/.env` para las pruebas autenticadas (no imprimirlo).

## Fase 1 — Revisión (agentes en paralelo)
Lanzar en paralelo, en un solo mensaje, los 5 revisores. A cada uno pasarle: el contexto de la Fase 0 (commit, URLs, cómo autenticarse), la lista de "problemas conocidos" vigente (sección siguiente) y la orden de **no editar archivos del repositorio** (pueden escribir en el scratchpad/temp).

| Agente | Foco |
|---|---|
| `qa-funcional` | Tests backend/frontend, lint, tipos, build, E2E, smoke de todas las rutas OpenAPI, pantallas sin errores de consola |
| `security-auditor` | Auth/autorización por ruta, secretos, CORS, rate limit, cabeceras, dependencias vulnerables, SAST, datos personales |
| `connections-auditor` | Postgres/Redis/Kafka, migraciones, fuentes OSINT externas, WebSockets, proxy, contratos frontend↔backend, variables de entorno |
| `performance-auditor` | Latencia, bloqueos del event loop, consultas, caché, bundle, carga |
| `release-engineer` | Docker, compose, nginx, CI/CD, backups, logging, configuración de producción |

Si un agente nuevo aún no está disponible como `subagent_type` (sesión iniciada antes de crearlo), usar `general-purpose` con el contenido de su archivo `.claude/agents/<nombre>.md` como instrucciones.

### Problemas conocidos a confirmar o descartar
Mantener esta lista sincronizada con el último informe (`22_PRODUCTION_READINESS.md`). Cada agente confirma/descarta los de su área con evidencia. En una re-revisión, la lista son todos los `PR-*` aún abiertos en ese informe (secciones 3 y 6), más lo "no verificado" de la revisión anterior.

### Lecciones de la primera ejecución (2026-12-19)
- Las rutas del backend **no** llevan prefijo `/api` (Vite y nginx lo quitan); el login es `POST /auth/login` y está limitado a 5/min: obtener **un** token en Fase 0 y compartirlo por archivo en el scratchpad.
- Usar `127.0.0.1`, no `localhost`, en scripts de Python en Windows (con `localhost` se añaden ~2 s por petición vía `::1`).
- `tests/conftest.py` usa `osint_db_test` y hace `drop_all`: **nunca** correr la suite contra `osint_db`.
- Builds de imágenes de varios GB en paralelo pueden hacer que Docker Desktop detenga los contenedores: lanzar los `docker build` del release-engineer de forma escalonada y verificar `docker ps` al terminar la Fase 1.
- Los agentes deben anotar todo dato que creen (usuarios de prueba, filas, bases temporales) para la sección de limpieza del informe.

## Fase 2 — Informe consolidado
1. Deduplicar (mismo problema visto por dos agentes = un hallazgo, conservar la mejor evidencia) y asignar IDs definitivos `PR-<n>` ordenados por severidad.
2. Escribir/actualizar `docs/audit/22_PRODUCTION_READINESS.md`: resumen ejecutivo, veredicto, checklist GO/NO-GO, tabla de hallazgos, detalle por hallazgo, lotes de corrección propuestos y lo no verificado.
3. Registrar los Bloqueantes/Altas accionables como `PW-*` en `20_PENDING_WORK.md` y los riesgos como `RSK-*` en `17_RISK_REGISTER.md` (skill `actualizar-auditoria`), con referencia cruzada al `PR-<n>`.
4. **Detenerse** y presentar al usuario el resumen y los lotes propuestos. No pasar a la Fase 3 sin su aprobación explícita del lote.

## Fase 3 — Corrección por lotes (`/revision-produccion corregir <lote>`)
1. Tomar solo los `PR-*` del lote aprobado, en orden de severidad.
2. Delegar cada uno al agente indicado en "Corrige":
   - backend general / rutas / seguridad (diff de `security-auditor`) → el orquestador aplica, o `pipeline-engineer` si es streaming/NLP/motores;
   - frontend / COP → `frontend-cop-specialist`;
   - tests faltantes o rotos → `test-writer`;
   - producción → `release-engineer` redacta el diff, se muestra al usuario y se aplica solo con su OK.
3. Tras **cada** hallazgo: correr la verificación del área (backend `pytest` del área + `ruff check`; frontend `npx tsc -b`, `npm run lint`, `npx vitest run`; rendimiento: re-medir). Si falla, revertir ese cambio, marcarlo y continuar o parar según el usuario.
4. Al cerrar el lote: re-ejecutar las verificaciones de Fase 1 afectadas, actualizar el checklist y el estado de cada `PR-*` en `22_PRODUCTION_READINESS.md`, y registrar en `19_CHANGES_APPLIED.md` (skill `actualizar-auditoria`).
5. Reportar: cerrados, pendientes, nuevos hallazgos surgidos y veredicto GO/NO-GO actualizado. Proponer el siguiente lote.

## Criterios GO / NO-GO
| # | Criterio | Cómo se verifica |
|---|---|---|
| G1 | 0 Bloqueantes abiertos; Altas cerradas o aceptadas por el usuario | tabla de hallazgos |
| G2 | `pytest` completo en verde y sin cuelgues | `pytest --timeout 120` |
| G3 | Frontend: `vitest`, `tsc -b`, `eslint`, `npm run build` en verde | comandos |
| G4 | E2E Playwright en verde contra la app levantada | `npm run test:e2e` |
| G5 | Ninguna ruta de `/openapi.json` devuelve 5xx en smoke autenticado | script de smoke |
| G6 | Todas las pantallas cargan sin errores de consola | navegador |
| G7 | Sin vulnerabilidades altas/críticas en dependencias | `pip-audit`, `npm audit --omit=dev` |
| G8 | Sin credenciales por defecto en producción; `validate_production()` pasa | revisión + prueba |
| G9 | `alembic upgrade head` funciona sobre base vacía | BD temporal |
| G10 | CI sin `continue-on-error` en jobs críticos | `ci.yml` |
| G11 | Imágenes Docker construyen y arrancan con healthcheck OK | `docker build` |
| G12 | p95 < 300 ms en endpoints cacheados, < 3 s en frío; carga corta sin errores | medición / Locust |

## No hacer
- No corregir nada en Fases 0–2.
- No aplicar cambios de producción sin OK explícito por cambio.
- No marcar un criterio como cumplido sin haber ejecutado su verificación.
- No crear documentos de auditoría paralelos: el informe vive en `22_PRODUCTION_READINESS.md` y el backlog en `20`/`17`.
