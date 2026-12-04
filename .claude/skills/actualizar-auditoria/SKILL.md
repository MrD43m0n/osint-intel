---
name: actualizar-auditoria
description: Usar inmediatamente después de cerrar, avanzar o invalidar cualquier ítem de docs/audit/20_PENDING_WORK.md o docs/audit/17_RISK_REGISTER.md, para que la documentación de auditoría no quede desincronizada del código. La invocan los demás subagentes y skills de osint-intel al terminar un cambio relevante.
---

# Sincronizar la documentación de auditoría

## Por qué existe esta skill
osint-intel ya tiene un sistema de tracking de deuda/riesgo vivo con IDs estables (`PW-*` en `docs/audit/20_PENDING_WORK.md`, `RSK-*` en `docs/audit/17_RISK_REGISTER.md`). Si el código cambia pero esos documentos no se actualizan, la próxima auditoría (humana o de IA) vuelve a reportar como "abierto" algo que ya se resolvió — exactamente lo que ya pasó con los hallazgos S-01/S-03 de `EVALUACION_ISO25010.md`. Esta skill evita que se repita.

## Pasos

1. Identificar el/los ID(s) afectados (`PW-XXX` y/o `RSK-XXX`) por el cambio que se acaba de hacer.
2. En `docs/audit/20_PENDING_WORK.md`: actualizar el campo **Estado** del ítem (Abierto → En progreso → Cerrado) y, si quedó cerrado, anotar en qué commit/PR se resolvió. No reescribir la descripción original del ítem, solo el estado y una nota de cierre.
3. En `docs/audit/17_RISK_REGISTER.md`, si el riesgo asociado bajó de severidad o probabilidad, actualizar esos campos y recalcular la prioridad (`Severidad × Probabilidad`), y actualizar el campo **Mitigación actual**.
4. Agregar una entrada nueva en `docs/audit/19_CHANGES_APPLIED.md` describiendo: qué se cambió, por qué, y qué ítem(s) `PW-*`/`RSK-*` afecta. Seguir el formato de las entradas ya existentes en ese archivo (leerlo primero para no romper el formato).
5. Si el cambio invalida un hallazgo de `EVALUACION_ISO25010.md` (como ya pasó con S-01/S-03), NO editar ese archivo directamente (es un snapshot histórico de una evaluación puntual) — en su lugar, dejar la nota de invalidación en `19_CHANGES_APPLIED.md` y mencionarlo explícitamente en el reporte al usuario.

## No hacer
- No crear un documento de auditoría nuevo y paralelo a los 22 que ya existen en `docs/audit/`.
- No renumerar ni renombrar los archivos existentes (`00_..` a `21_..`).
- No marcar un ítem como "Cerrado" sin verificación real (tests pasando, código efectivamente desplegado/mergeado) — si quedó parcial, usar "En progreso" y decir qué falta.
