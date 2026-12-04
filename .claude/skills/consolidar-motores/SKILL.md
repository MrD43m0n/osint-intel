---
name: consolidar-motores
description: Usar cuando se pida unificar o eliminar la duplicación entre risk_engine/risk_engine_v2 o correlation_engine/correlation_engine_v2 en osint-intel. Guía la migración como un cambio de consumidores, no como un simple borrado del "duplicado".
---

# Consolidar risk_engine / correlation_engine (v1 ↔ v2)

## Contexto del problema
- `backend/app/services/risk_engine/` (paquete, v1) lo consumen: `event_engine.py`, `sitrep_service.py`, `streaming/risk_consumer.py` — este último es el **pipeline Kafka en vivo**.
- `backend/app/services/risk_engine_v2.py` lo consumen: `routes/c2_enhanced.py`, `seed_risk_demo.py` — el **módulo C2/COP**.
- Mismo patrón en `correlation_engine.py` (v1) vs `correlation_engine_v2.py` (usado también por `c2_enhanced.py`).
- `docs/audit/09_RISK_ENGINE_REVIEW.md` ya documenta una revisión técnica previa de esto — leerlo primero, puede ya tener una recomendación de cuál versión mantener y por qué.

## Pasos

1. Leer `docs/audit/09_RISK_ENGINE_REVIEW.md` completo. Si ya recomienda una dirección (mantener v1 o v2), seguirla salvo razón nueva para cambiar — no repetir el análisis desde cero.
2. Mapear con grep **todos** los import de `risk_engine`, `risk_engine_v2`, `correlation_engine`, `correlation_engine_v2` en `backend/app/` (routers, consumers, scripts de seed, tests).
3. Diseñar la interfaz común: identificar qué métodos/firma necesita cada consumidor y qué versión los cubre mejor (o si hace falta una interfaz nueva que ambas implementen).
4. Migrar consumidor por consumidor, uno a la vez, corriendo `pytest` después de cada uno — nunca migrar todos de golpe.
5. Una vez que ningún archivo importe la versión descartada, eliminarla (y su test asociado si quedó obsoleto) en un commit separado y explícito.
6. Correr la suite completa de backend (`pytest`) y los tests de integración del pipeline antes de considerar terminada la consolidación.
7. Delegar a la skill `actualizar-auditoria` la actualización de `docs/audit/09_RISK_ENGINE_REVIEW.md` (nota de cierre) y `docs/audit/16_TECHNICAL_DEBT.md`/`20_PENDING_WORK.md` si la duplicación estaba registrada ahí.

## No hacer
- No borrar ningún archivo de motor antes de confirmar que cero consumidores lo importan.
- No asumir que "v2" es siempre la versión más nueva/correcta — v1 es el que corre en el pipeline en vivo y puede ser el que se deba mantener.
