---
name: testing-frontend-bootstrap
description: Usar para instalar y configurar testing de frontend en osint-intel (hoy no existe ninguno) y escribir los primeros tests. Cierra el ítem PW-T01 de docs/audit/20_PENDING_WORK.md. Invocar la primera vez que se necesite agregar un test a un componente, store o servicio de frontend/.
---

# Bootstrap de testing de frontend (PW-T01)

## Contexto
`docs/audit/20_PENDING_WORK.md` (PW-T01) pide: "Setup Vitest + RTL, tests de stores (Zustand), tests de servicios API, tests de componentes críticos (Dashboard, Login, COP), integración en CI. Criterio de éxito: cobertura mínima 40% en componentes críticos, ejecución automática en CI." Hoy `frontend/package.json` no tiene Jest/Vitest/Testing Library ni ningún archivo `*.test.*`/`*.spec.*`.

## Pasos (solo la primera vez que se invoque; si Vitest ya está instalado, saltar al paso 4)

1. Instalar dependencias de dev en `frontend/`: `vitest`, `@vitest/ui` (opcional), `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom`.
2. Crear `frontend/vitest.config.ts` extendiendo la config de `vite.config.ts` existente (mismo alias de paths, mismo plugin de React), con `environment: "jsdom"` y `setupFiles` apuntando a un nuevo `frontend/src/test/setup.ts` que importe `@testing-library/jest-dom`.
3. Agregar script `"test": "vitest run"` (y opcionalmente `"test:watch": "vitest"`) a `frontend/package.json`.
4. Escribir los primeros tests, en este orden de prioridad (coincide con el criterio de éxito de PW-T01):
   - `frontend/src/store/useAuthStore.ts` — login/logout/persistencia.
   - Un servicio de `frontend/src/services/*.service.ts` (empezar por el que esté tocando la tarea actual, o `risk.service.ts` si no hay tarea específica).
   - `frontend/src/components/pages/LoginPage.tsx` y algún componente crítico de `components/cop/` (ej. `CopKpiBar.tsx` o `SeverityBadge.tsx`, son los más pequeños y aislados para empezar).
5. Integrar en CI: agregar un paso `npm run test` al job `frontend-lint` (o uno nuevo) de `.github/workflows/ci.yml`, junto a `eslint`/`tsc`/`build`.
6. Correr `cd frontend && npm run test` y confirmar que pasa antes de terminar.
7. Delegar a `actualizar-auditoria` marcar PW-T01 como "En progreso" o "Cerrado" (según cobertura alcanzada) en `docs/audit/20_PENDING_WORK.md`.

## No hacer
- No instalar Jest además de Vitest — Vitest es la opción recomendada en el propio PW-T01 y es más compatible con el setup de Vite ya existente.
- No marcar PW-T01 como cerrado hasta no alcanzar al menos los componentes críticos listados (Login, Dashboard/COP) con tests pasando.
