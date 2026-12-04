---
name: ronda-mejora
description: Orquestador del backlog técnico de osint-intel. Invocar con "/ronda-mejora" o "/ronda-mejora N" cuando el usuario quiera avanzar el proyecto hacia cumplir su propósito, ejecutando una tanda del backlog ya priorizado en docs/audit/20_PENDING_WORK.md y docs/audit/17_RISK_REGISTER.md, delegando cada ítem al subagente especializado correspondiente.
---

# /ronda-mejora [N]

Ejecuta una ronda de N ítems (default 2–3 si no se especifica) del backlog técnico de osint-intel, de punta a punta: selección → delegación → verificación → sincronización de documentación.

## Paso 1 — Leer el backlog
Leer completos `docs/audit/20_PENDING_WORK.md` y `docs/audit/17_RISK_REGISTER.md`.

## Paso 2 — Filtrar y priorizar
- Excluir ítems organizacionales no delegables a un subagente de código: **PW-S01** (pentest externo), **PW-S02** (compliance legal Ley 29733), **PW-S04** (penetration testing manual) — depende de PW-S01. Para estos, solo reportarlos al usuario como "requieren acción humana/externa", no intentar ejecutarlos.
- De los ítems técnicos restantes, descartar los que tengan una dependencia todavía "Abierta" según la sección "Dependencias entre Ítems" de `20_PENDING_WORK.md` (ej. no tomar PW-T02/PW-T03 antes de que PW-T01 esté al menos "En progreso" con el framework instalado; no tomar PW-O02 antes de PW-O03).
- Ordenar los candidatos restantes por Prioridad (P1 primero) y, dentro de la misma prioridad, por menor esfuerzo estimado (quick wins primero).
- Seleccionar los primeros N (default 2–3).

## Paso 3 — Delegar cada ítem seleccionado
Mapeo ítem → subagente/skill:

| Ítem | Subagente/skill |
|------|------------------|
| PW-T01, PW-T02, PW-T03 | `testing-frontend-bootstrap` (si PW-T01) + subagente `frontend-cop-specialist` o `test-writer` |
| PW-O01, PW-O02, PW-O03 (observabilidad) | subagente `pipeline-engineer` |
| PW-S03 (gestión de secretos) | subagente `security-auditor` |
| RSK-003, RSK-008 (verificación, no remediación legal) | skill `auditoria-seguridad` + subagente `security-auditor` |
| RSK-004, RSK-005, RSK-006 (Kafka/Redis/Postgres resiliencia) | subagente `pipeline-engineer` |
| RSK-007 (deriva NLP) | subagente `pipeline-engineer` |
| PW-D01, PW-D02, PW-D03 (documentación) | cualquier subagente que haya tocado la decisión/área relacionada — no se dispara solo |
| Nueva fuente OSINT (fuera del backlog formal, si el usuario lo pide en la misma ronda) | subagente `osint-source-integrator` + skill `agregar-fuente-osint` |

Para cada ítem: invocar el subagente con el contexto del ítem (ID, descripción, alcance mínimo, criterio de éxito tal como están en `20_PENDING_WORK.md`/`17_RISK_REGISTER.md`) y dejarlo trabajar de forma independiente antes de pasar al siguiente ítem.

## Paso 4 — Verificar
Después de cada ítem (no al final de todos, para aislar regresiones):
- Backend: `cd backend && pytest && ruff check . && mypy app --ignore-missing-imports --no-strict-optional`.
- Frontend (si aplica): `cd frontend && npm run lint && npx tsc -b` (+ `npm run test` si ya existe la suite).

Si algo falla, detener esa ronda para ese ítem, reportarlo, y no continuar con los ítems restantes hasta resolverlo o decidir con el usuario saltarlo.

## Paso 5 — Sincronizar documentación
Invocar la skill `actualizar-auditoria` por cada ítem cerrado o avanzado, para reflejar el nuevo estado en `20_PENDING_WORK.md`, `17_RISK_REGISTER.md` y `19_CHANGES_APPLIED.md`.

## Paso 6 — Reporte final
Resumir al usuario: qué IDs se cerraron, cuáles quedaron "en progreso" y por qué, cuáles se omitieron (organizacionales o bloqueados por dependencia), y qué comandos de verificación se corrieron con su resultado real (nunca inventar que algo pasó si no se ejecutó).

## No hacer
- No ejecutar más de N ítems sin preguntar al usuario si quiere continuar.
- No tocar `docker-compose.yml`/producción ni iniciar PW-S01/PW-S02/PW-S04 como si fueran tareas de código.
- No marcar nada como cerrado sin haber corrido la verificación real del Paso 4.
