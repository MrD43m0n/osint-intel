---
name: auditoria-seguridad
description: Usar para re-verificar el estado real de los hallazgos de seguridad ya documentados de osint-intel, sin re-auditar desde cero. Invocar antes de reportar cualquier hallazgo de EVALUACION_ISO25010.md, docs/audit/03_SECURITY_AUDIT.md o docs/audit/17_RISK_REGISTER.md como "abierto", o periódicamente como chequeo de deriva de seguridad.
---

# Auditoría de seguridad incremental

## Por qué existe esta skill
El repo ya tiene una auditoría de seguridad completa (`EVALUACION_ISO25010.md`, `docs/audit/03_SECURITY_AUDIT.md`, `docs/audit/17_RISK_REGISTER.md`) y un historial de remediaciones (`AI_WORK_REPORT.md`). Esos documentos **no siempre reflejan el estado actual del código** — ya se confirmó que los hallazgos S-01 (JWT_SECRET hardcodeado) y S-03 (CORS `*`) de `EVALUACION_ISO25010.md` estaban mitigados en `docker-compose.yml` al momento de escribir esta skill, probablemente por cambios posteriores no reflejados en ese documento. Re-auditar todo desde cero sería redundante y lento; esta skill solo actualiza el delta.

## Pasos

1. Leer `EVALUACION_ISO25010.md` (sección 5, hallazgos S-01 a S-04 y de impacto medio) y `docs/audit/03_SECURITY_AUDIT.md`.
2. Leer `docs/audit/17_RISK_REGISTER.md`, enfocado en RSK-003 (acceso no autorizado) y RSK-008 (Ley 29733).
3. Para cada hallazgo, verificar contra el código actual con grep/lectura directa:
   - S-01/S-03/S-04 → `docker-compose.yml`, `backend/.env.example`, `backend/app/core/config.py`.
   - S-02 (llamadas bloqueantes) → `backend/app/services/nlp_service.py`, `embedding_service.py` (buscar `await` cerca de llamadas a spaCy/sentence-transformers sin `run_in_executor`).
   - Rate limiter en memoria vs Redis → `backend/app/core/rate_limiter.py`.
   - PW-S03 (gestión de secretos) → confirmar si sigue usando `.env` plano o ya hay algún gestor de secretos.
4. Clasificar cada hallazgo como: **Mitigado** (ya no aplica, con evidencia de archivo:línea), **Parcial** (mejoró pero no cumple el criterio de éxito original), o **Abierto** (sigue igual).
5. Reportar al usuario solo el delta: qué cambió desde la última auditoría conocida, no repetir lo que ya estaba documentado sin cambios.
6. Si algo pasó de Abierto a Mitigado/Parcial, delegar a la skill `actualizar-auditoria` para sincronizar `docs/audit/19_CHANGES_APPLIED.md` y `20_PENDING_WORK.md` (no editar `EVALUACION_ISO25010.md` directamente salvo que el usuario lo pida explícitamente — es un snapshot histórico).

## No hacer
- No volver a ejecutar bandit/ruff/pip-audit completos si solo se necesita verificar 1-2 hallazgos puntuales — usar grep dirigido primero.
- No modificar `docker-compose.yml`, secretos o configuración de producción sin confirmación explícita del usuario.
