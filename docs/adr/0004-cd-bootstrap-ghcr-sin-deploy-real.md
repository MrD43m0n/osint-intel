# ADR-0004: CD acotado a build+publish de imágenes Docker a GHCR, sin ningún paso de deploy real

**Estado:** Aceptado
**Fecha:** 2026-12-14 (ronda 7)
**Relacionado:** `PW-I03` de `docs/audit/20_PENDING_WORK.md`; sección 27 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

`PW-I03` pide un pipeline de CD completo: "build → test → scan → deploy staging → approval → deploy production → verify → rollback on failure", con criterio de éxito "deploy a staging automático en cada merge a main, deploy a producción con un click y verificación post-deploy". Su dependencia explícita (`PW-T01` con tests corriendo en CI) ya estaba satisfecha desde varias rondas antes.

El problema de fondo: no existe ningún entorno de staging ni de producción real al que desplegar. El proyecto ya tenía un job `docker-build` en `.github/workflows/ci.yml` que construye las imágenes de backend/frontend (usando los `Dockerfile` ya existentes) pero no las publica a ningún registro ni las usa para nada más allá de validar que el build no esté roto.

## Decisión

Implementar únicamente el primer eslabón verificable de principio a fin sin depender de infraestructura inexistente: un job nuevo `cd-publish-images` en `.github/workflows/ci.yml` que, solo en push a `main` y solo tras pasar `backend-test`/`frontend-lint`, hace login a GitHub Container Registry (GHCR) con `docker/login-action` usando `secrets.GITHUB_TOKEN` (sin introducir ningún secreto nuevo en el repo, cumpliendo la regla del proyecto de no commitear secretos reales) y publica dos imágenes (`ghcr.io/<repo>-backend`, `ghcr.io/<repo>-frontend`) con tags `:latest` y `:sha-<7 chars>`, reusando los mismos `Dockerfile` que ya usa `docker-build`. El job queda en `continue-on-error: true`, mismo patrón ya usado en el proyecto para otros jobs que corren por primera vez en CI real sin poder verificarse localmente (`pip-audit`, `npm audit`, `backend-migration-test`, `frontend-e2e`).

Explícitamente, no se implementó ningún paso de deploy (ni a staging ni a producción), ni el gate de approval manual, ni verificación post-deploy, ni rollback automático — todo eso queda fuera de esta ronda y documentado como pendiente en la nota de avance de `PW-I03`.

## Alternativas consideradas

- **Esperar a tener un entorno de staging antes de tocar nada de CD**, en vez de avanzar con un primer paso parcial: descartada — se prefirió dejar resuelto y verificable el eslabón que sí se puede construir hoy (build+publish de imágenes versionadas), para que el día que exista staging el siguiente paso (deploy automático) solo tenga que consumir imágenes ya publicadas por tag, en vez de arrancar desde cero.
- **Usar un registro de contenedores distinto a GHCR** (Docker Hub, un registry privado) (inferencia razonable, no documentada explícitamente como alternativa evaluada): no hay registro de que se evaluaran otras opciones; GHCR se eligió previsiblemente porque el repo ya vive en GitHub y el login puede hacerse con el `GITHUB_TOKEN` que Actions genera automáticamente por ejecución, sin gestionar ni rotar credenciales de un registro externo — ventaja directa dado que el proyecto evita explícitamente introducir secretos nuevos.
- **Hacer el job bloqueante desde el inicio** (`continue-on-error: false`): descartado por la misma razón que otros jobs nuevos del pipeline — es la primera vez que corre en CI real (sin Docker disponible en el entorno de desarrollo para verificarlo localmente antes del push), así que forzarlo a bloquear el pipeline desde el primer run habría arriesgado romper CI por un fallo de configuración no relacionado con el código de la aplicación.
- **Construir ya el gate de approval manual y el deploy a staging simulándolo contra algún entorno efímero** (p. ej. un contenedor local en el propio runner de CI, sin staging real): no se adoptó — simular un "staging" ficticio dentro del propio runner no habría probado nada representativo del problema real (una infraestructura de staging persistente, con su propia configuración de red/secretos/base de datos), y habría dado una falsa sensación de progreso sobre `PW-I03`.

## Consecuencias

**Positivas:**
- Cada push a `main` que pasa tests deja automáticamente una imagen versionada y trazable (`:sha-<short>`) en GHCR, lista para ser consumida por un despliegue futuro sin trabajo adicional de build.
- No se introdujo ningún secreto nuevo ni credencial de larga duración — el mecanismo de autenticación es el `GITHUB_TOKEN` efímero que Actions ya gestiona.
- El job reutiliza los `Dockerfile` ya validados por el job `docker-build` existente, minimizando riesgo de que el build en sí falle por motivos nuevos.

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- No se pudo verificar un build/push Docker real en el entorno donde se desarrolló (sin Docker CLI/daemon disponible) — solo se validó la sintaxis YAML del workflow y se revisaron manualmente los `Dockerfile`; la confirmación real depende de la primera ejecución en GitHub Actions tras el push a `main`.
- El job sigue en `continue-on-error: true`, así que un fallo real de login/push a GHCR hoy no se nota en el estado del pipeline — queda como seguimiento manual hasta la primera confirmación real.
- `PW-I03` sigue en "En progreso", muy lejos de su criterio de éxito completo: falta, en orden lógico, (1) un entorno de staging real (bloqueante — no existe hoy), (2) deploy automático a staging consumiendo las imágenes ya publicadas, (3) gate de approval manual para producción vía GitHub Environments, (4) deploy a producción con verificación post-deploy, (5) rollback automático ante fallo de health check. Ninguno de estos cinco pasos tiene código ni configuración todavía.
