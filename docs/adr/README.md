# Architecture Decision Records (ADR)

Este directorio documenta, en formato ADR, decisiones de arquitectura que **ya se tomaron y aplicaron realmente** en osint-intel, con evidencia verificable en el repo (commits, código, resultados de test reales documentados en `docs/audit/19_CHANGES_APPLIED.md`).

## Qué es un ADR aquí

No son documentos de diseño especulativo ni listas de buenas prácticas genéricas. Cada ADR de esta carpeta:

- Describe una decisión real, tomada en una ronda de mejora concreta del proyecto (ver numeración de commits y secciones de `docs/audit/19_CHANGES_APPLIED.md`).
- Cita la sección exacta de `19_CHANGES_APPLIED.md` (y, cuando aplica, el ítem `PW-*`/`RSK-*` de `20_PENDING_WORK.md`/`17_RISK_REGISTER.md`) que sustenta el contexto y la decisión — no reconstruye historia que no esté documentada.
- Distingue explícitamente lo que el proyecto evaluó/decidió realmente de lo que es una inferencia razonable del redactor (marcada como tal) sobre alternativas que probablemente se descartaron por motivos técnicos obvios pero no quedaron escritas en ningún documento.
- Usa el formato MADR simplificado: Contexto, Decisión, Alternativas consideradas, Consecuencias.

## Alcance actual

Este primer lote (parte del ítem `PW-D01` de `docs/audit/20_PENDING_WORK.md`, alcance acotado a lo ya aplicado en 7 rondas de mejora recientes) no cubre todas las decisiones de arquitectura originales del proyecto (FastAPI vs Django, Kafka vs RabbitMQ, pgvector, spaCy, etc. — esas no tienen hoy evidencia documental de una evaluación de alternativas real, y por tanto no se documentan aquí todavía como ADR formal). Cubre, en cambio, decisiones tomadas durante las rondas de mejora ya ejecutadas, donde sí existe ese rastro.

## Índice

| ADR | Título | Relacionado |
|-----|--------|-------------|
| [0001](0001-testing-framework-frontend.md) | Vitest + React Testing Library para unit/component testing, Playwright para E2E | PW-T01, PW-T02 |
| [0002](0002-observabilidad-opentelemetry-prometheus.md) | OpenTelemetry (tracing) + Prometheus (métricas) como stack de observabilidad, sin collector desplegado todavía | PW-O01, PW-O03 |
| [0003](0003-estrategia-migraciones-alembic.md) | Reescribir la migración baseline de Alembic en vez de abandonar Alembic o `create_all()` | PW-I04, RSK-006 |
| [0004](0004-cd-bootstrap-ghcr-sin-deploy-real.md) | CD acotado a build+publish de imágenes a GHCR, sin deploy real todavía | PW-I03 |
| [0005](0005-redis-persistencia-aof.md) | Redis AOF (`everysec`) en vez de RDB o ambos, para persistencia | RSK-005 |
| [0006](0006-migracion-python-jose-a-pyjwt.md) | Migrar de `python-jose` a `PyJWT` en vez de documentar el riesgo como aceptado | RSK-010 |
| [0007](0007-integracion-clasificador-ml-pipeline-streaming.md) | Integrar el clasificador ML en el pipeline de streaming como campo informativo aditivo | RSK-007 |

## Pendiente

El resto del alcance de `PW-D01` (10–15 ADRs cubriendo decisiones arquitectónicas originales del proyecto: framework backend, message broker, base de datos/pgvector, stack NLP, autenticación, estrategia de despliegue) sigue abierto en `docs/audit/20_PENDING_WORK.md` — queda para una ronda futura con tiempo dedicado a reconstruir ese contexto histórico de forma responsable (entrevistas al equipo original o evidencia documental adicional, no inferencia).
