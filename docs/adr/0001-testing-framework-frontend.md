# ADR-0001: Vitest + React Testing Library para testing unitario/de componentes, Playwright para E2E

**Estado:** Aceptado
**Fecha:** 2026-12-04 (Vitest + RTL, bootstrap inicial) — 2026-12-14 (Playwright, bootstrap E2E)
**Relacionado:** `PW-T01` y `PW-T02` de `docs/audit/20_PENDING_WORK.md`; secciones 7, 9, 12, 16, 18, 21, 24 (PW-T01) y 22, 25 (PW-T02) de `docs/audit/19_CHANGES_APPLIED.md`; skill `.claude/skills/testing-frontend-bootstrap/SKILL.md`

## Contexto

Hasta la ronda del 2026-12-04, `frontend/` no tenía ningún framework de testing instalado (`PW-T01`, confirmado por la skill `testing-frontend-bootstrap`: "hoy `frontend/package.json` no tiene Jest/Vitest/Testing Library ni ningún archivo `*.test.*`/`*.spec.*`"). El criterio de éxito de `PW-T01` pedía "Setup Vitest + RTL, tests de stores (Zustand), tests de servicios API, tests de componentes críticos (Dashboard, Login, COP), integración en CI... cobertura mínima 40% en componentes críticos, ejecución automática en CI".

El frontend ya usaba Vite (no Create React App ni webpack) como bundler/dev server, con `vite.config.ts` configurando el plugin de React y Tailwind v4. `PW-T02` (tests E2E), con `PW-T01` como dependencia satisfecha, pedía separadamente cobertura de flujos críticos de punta a punta (login, dashboard/COP, eventos, alertas, SITREP).

## Decisión

**Unitario/componentes:** Vitest + `@testing-library/react` + `@testing-library/jest-dom` + `@testing-library/user-event`, con `jsdom` como entorno DOM. `frontend/vitest.config.ts` reutiliza los mismos plugins que `vite.config.ts` (React, Tailwind), añadiendo `environment: "jsdom"`, `setupFiles` y `globals: true`. Se integró en CI como paso `npm run test` del job `frontend-lint` (sección 7). En la sección 16 se fijó permanentemente `coverage.all: true` en `vitest.config.ts` para que el porcentaje reportado sea siempre el real sobre todo `frontend/src/`, no solo sobre el subconjunto de archivos que los tests ya importan (la sección 9 y 12 habían detectado que, sin esa bandera, el número reportado (~40–49%) era engañoso frente al real medido manualmente (~11–14%)).

**End-to-end:** Playwright (`@playwright/test`), no Cypress, instalado en la ronda 6 (sección 22) con `frontend/playwright.config.ts` apuntando a un proyecto único Chromium y un `webServer` que construye y sirve un build real del frontend (`npm run build && npm run preview`). Integrado en CI como job `frontend-e2e` no bloqueante (`continue-on-error: true`, mismo patrón que otros jobs experimentales del pipeline).

## Alternativas consideradas

- **Jest en vez de Vitest** (inferencia razonable, no documentada explícitamente como alternativa evaluada en ningún documento del repo): Jest es la opción más común históricamente para testing de React, pero requeriría su propio transformador de TypeScript/JSX y no comparte configuración con el bundler ya usado por el proyecto (Vite). La skill `testing-frontend-bootstrap` instruye explícitamente "No instalar Jest además de Vitest — Vitest es la opción recomendada en el propio PW-T01 y es más compatible con el setup de Vite ya existente", lo que confirma que la decisión de descartar Jest sí fue explícita en el proyecto, aunque el documento no detalla una comparación punto por punto.
- **Cypress en vez de Playwright** (inferencia razonable, no documentada explícitamente): Cypress es la alternativa más conocida para E2E en proyectos React, pero el enunciado de `PW-T02` y la implementación real (sección 22) fueron directamente con Playwright, sin registro de que se evaluara Cypress ni una justificación explícita en los documentos de auditoría — se adopta como dato (lo que se construyó) más que como decisión comparada y documentada.
- **No instrumentar cobertura real (`coverage.all: true`)**: se consideró implícitamente al medir temporalmente el número "honesto" en las secciones 9 y 12 antes de fijarlo de forma permanente en la sección 16; la alternativa de dejar el número optimista (default de v8, solo archivos tocados por tests) se descartó porque inflaba artificialmente el progreso reportado hacia el 40% del criterio de éxito de `PW-T01`.

## Consecuencias

**Positivas:**
- Config de testing comparte plugins/alias con el bundler de desarrollo (Vite), reduciendo duplicación de configuración.
- CI ejecuta tests automáticamente desde la primera ronda (sección 7), cumpliendo ese criterio de éxito de `PW-T01` desde el inicio.
- El número de cobertura reportado en CI es, desde la sección 16, el real sobre todo `frontend/src/`, no uno inflado.
- Playwright corre contra un build real servido localmente (no mocks de servidor de desarrollo), dando mayor confianza en los flujos probados (login, sección 22; dashboard/COP, sección 25).

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- La cobertura real de Vitest, incluso tras 7 rondas de `PW-T01` (secciones 7 a 24), llegó solo a ~29.42% statements al cierre de la sección 24 — sigue por debajo del 40% exigido por el criterio de éxito del ítem; la masa de código sin cubrir es sobre todo `CopMap.tsx` y las capas de mapa de Leaflet, paneles grandes de `components/cop/`, y varias páginas grandes (`BomberosPage`, `DelitoUnificadoPage`, `SutranPage`, etc.). `PW-T01` sigue en estado "En progreso", no cerrado.
- Playwright (`frontend-e2e` en CI) sigue en `continue-on-error: true` y cubre solo 2 flujos (login, dashboard/COP) de los 4-5 mínimos esperados por `PW-T02` (falta eventos/alertas/SITREP/recursos-tareas); tampoco usa `storageState` para persistir sesión entre specs, repitiendo el mock de login en cada test.
- Ejecutar Vitest y Playwright en paralelo sobre el mismo working tree generó un falso positivo documentado en la sección 26 de `19_CHANGES_APPLIED.md` (fallo transitorio por archivos compartidos entre subagentes concurrentes, no un bug real) — riesgo operativo a tener en cuenta si se repite el patrón de trabajo en paralelo.
- Hubo que agregar `test.exclude: ["**/node_modules/**", "**/dist/**", "e2e/**"]` a `vitest.config.ts` (sección 22) porque, sin esa exclusión, Vitest intentaba recolectar también los specs de Playwright por coincidencia de glob — un costo de fricción directo de tener ambos frameworks conviviendo en el mismo paquete `frontend/`.
