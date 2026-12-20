# osint-intel

## Propósito

Plataforma OSINT de monitoreo y análisis de eventos en Perú, orientada a uso institucional/gubernamental (sala situacional / Common Operating Picture — COP, generación de SITREP). Ingiere fuentes públicas reales, las procesa con NLP en español y correlación de eventos, calcula riesgo y genera alertas, con visualización en mapas y paneles para analistas.

## Arquitectura

Resumen (detalle completo en [docs/audit/02_CURRENT_ARCHITECTURE.md](../docs/audit/02_CURRENT_ARCHITECTURE.md)):

- **Backend**: FastAPI (Python 3.12), 29 routers en `backend/app/routes/`. SQLAlchemy 2.0 + Alembic sobre PostgreSQL 15 + pgvector. Redis para cache/rate limiting. Kafka (+Zookeeper) para el pipeline de streaming.
- **Pipeline**: ingesta (scrapers/APIs reales) → Kafka (`raw-items`) → NLP español (spaCy + sentence-transformers) → extracción de eventos/embeddings → correlación → motor de riesgo → alertas. Ver `backend/app/services/streaming/pipeline.py` y los consumers en esa misma carpeta.
- **Fuentes OSINT reales**: noticias (`services/scrapers.py`, `noticias_service.py`), sismos IGP (`sismos_service.py`), bomberos (`bomberos_service.py`), tránsito SUTRAN (`sutran_service.py`), avisos marítimos CNAT (`cnat_service.py`), criminalidad Datacrim/INEI (`datacrim_service.py`), fuentes militares (`militares_service.py`).
- **Frontend**: React 19 + TypeScript + Vite + Tailwind v4, React Router v7, Zustand (sin Redux), Leaflet/react-leaflet para mapas, Recharts para gráficos, WebSockets con reconexión para eventos en vivo. Módulo grande: `frontend/src/components/cop/` (COP: mapa táctico, geofencing, SITREP, correlación, KPIs).

## Comandos de desarrollo

- Arranque local completo: `./run.sh` (genera `backend/.env` si falta, levanta infraestructura Docker).
- Solo infraestructura: `docker-compose up -d db redis zookeeper kafka`.
- Backend: `cd backend && pytest` · `ruff check .` · `mypy app --ignore-missing-imports --no-strict-optional`.
- Frontend: `cd frontend && npm run dev` · `npm run lint` · `npm run build` (no existe `npm test` todavía — ver gotcha de testing abajo).

## Gotchas conocidos

- **Motores duplicados v1/v2**: `backend/app/services/risk_engine/` (paquete, v1) lo consumen `streaming/risk_consumer.py`, `event_engine.py`, `sitrep_service.py` — es el **pipeline en vivo**. `backend/app/services/risk_engine_v2.py` lo consumen `routes/c2_enhanced.py` y `seed_risk_demo.py` — es el **módulo C2/COP**. Mismo patrón en `correlation_engine.py` (v1) vs `correlation_engine_v2.py`. Nunca borrar uno asumiendo que es "el viejo" sin mapear antes todos sus consumidores (ver skill `consolidar-motores`).
- **Patrón para agregar una fuente OSINT nueva**: `routes/<fuente>.py` + `services/<fuente>_service.py` (+ modelo si aplica + registro en el scheduler de `ingestion_service.py` + router registrado en `app/main.py`). Ejemplos de referencia: `datacrim`, `bomberos`, `sutran`, `sismos`, `cnat`. Ver skill `agregar-fuente-osint`.
- **Documentación viva, no duplicar**: `docs/audit/00..21_*.md` (numeración fija, no renombrar), `docs/FASE_*.md` (cambios ya aplicados por fase), `IDEAS_MEJORA.md` (roadmap de producto), `EVALUACION_ISO25010.md` (evaluación de calidad), `AI_WORK_REPORT.md` (historial de una auditoría de IA previa). El informe de salida a producción (veredicto GO/NO-GO, hallazgos `PR-*`) vive en `docs/audit/22_PRODUCTION_READINESS.md`. El backlog técnico vigente con IDs estables vive en `docs/audit/20_PENDING_WORK.md` (ítems `PW-*`) y `docs/audit/17_RISK_REGISTER.md` (ítems `RSK-*`). Al cerrar un ítem: actualizar `docs/audit/19_CHANGES_APPLIED.md` y tachar el ítem en `20_PENDING_WORK.md`, nunca crear un documento de auditoría paralelo.
- **No confiar en hallazgos de seguridad "de memoria"**: `EVALUACION_ISO25010.md` describe secretos hardcodeados en `docker-compose.yml` (S-01/S-03/S-04), pero al verificar el código actual esos hallazgos ya parecen mitigados (el compose usa `env_file`, no valores en texto plano) — probablemente por el trabajo descrito en `AI_WORK_REPORT.md`, posterior a esa evaluación. Siempre re-verificar contra el código antes de reportar un hallazgo como abierto (ver skill `auditoria-seguridad`).
- **Sin tests de frontend** (`PW-T01` en `20_PENDING_WORK.md`): no hay Vitest/Jest/RTL configurado. Ver skill `testing-frontend-bootstrap`.

## Qué NO hacer

- No modificar `docker-compose.yml` ni nada relacionado a producción sin confirmación explícita del usuario.
- No commitear archivos `.env` ni secretos reales (JWT_SECRET, contraseñas, API keys).
- Si se hace una auditoría nueva de punta a punta, seguir las reglas ya establecidas en `PROMPT_AUDITORIA_OSINT_INTEL.md` (rama git dedicada, nada destructivo, no inventar resultados de pruebas).
- No tratar los ítems organizacionales del backlog (`PW-S01`, `PW-S02`, `PW-S04` — pentest externo, compliance legal Ley 29733) como tareas de código: son acciones humanas/administrativas, solo se reportan.

## Infraestructura Claude Code de este proyecto

- Subagentes en `.claude/agents/`: `security-auditor`, `pipeline-engineer`, `osint-source-integrator`, `frontend-cop-specialist`, `test-writer`, y los revisores de salida a producción `qa-funcional`, `connections-auditor`, `performance-auditor`, `release-engineer` (este último solo propone diffs de archivos de producción).
- Skills en `.claude/skills/`: `agregar-fuente-osint`, `auditoria-seguridad`, `consolidar-motores`, `testing-frontend-bootstrap`, `actualizar-auditoria`, la orquestadora `ronda-mejora` (comando `/ronda-mejora [N]`) que selecciona ítems del backlog y los delega a los subagentes anteriores, y la orquestadora `revision-produccion` (comando `/revision-produccion`, y `/revision-produccion corregir <lote>`) que revisa funcionamiento, seguridad, conexiones y rendimiento con los revisores, emite el informe GO/NO-GO y corrige por lotes solo con aprobación.
