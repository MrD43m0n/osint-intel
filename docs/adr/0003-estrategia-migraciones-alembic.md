# ADR-0003: Reescribir la migración baseline de Alembic en vez de abandonar Alembic o `create_all()`

**Estado:** Aceptado
**Fecha:** 2026-12-05 (reescritura de la baseline) — 2026-12-07 (decisión sobre el SQL legado asociado)
**Relacionado:** `PW-I04` (nota de avance completa) y `RSK-006` de `docs/audit/20_PENDING_WORK.md`/`docs/audit/17_RISK_REGISTER.md`; secciones 10, 13 y 19 de `docs/audit/19_CHANGES_APPLIED.md`

## Contexto

La sección 10 de `19_CHANGES_APPLIED.md` (2026-12-04) documentó el hallazgo raíz de `PW-I04`: `backend/migrations/versions/71175197a3d9_initial_schema.py`, la primera migración de la cadena de Alembic, no contenía ningún `op.create_table()` — solo `alter_column`/`drop_index`/`create_index` sobre tablas que asumía ya existentes. `alembic upgrade head --sql` contra una base vacía confirmaba que la primera instrucción real fallaría con `relation "cop_layer_items" does not exist`. La causa de fondo: el esquema real de la app siempre se crea en cada arranque vía `Base.metadata.create_all(bind=engine)` (`backend/app/main.py:27`, también en `init_db.py`/`migrate.py`) — Alembic nunca corrió en el flujo de despliegue real (sin `alembic upgrade` en `Dockerfile`/`docker-compose.yml`/`run.sh`), y las migraciones existentes se habían generado por autogenerate contra una base ya parcialmente poblada por `create_all()`, no contra una base vacía.

Esto confirmaba y agravaba el riesgo ya documentado en `RSK-006` ("parte del esquema evolucionó fuera de Alembic"): en realidad era *la totalidad* del bootstrap la que ocurría fuera de Alembic, no solo una parte.

## Decisión

Se reescribió el contenido de `upgrade()`/`downgrade()` de `71175197a3d9_initial_schema.py` **manteniendo el mismo `revision`/`down_revision`** (cadena intacta, sin insertar una migración nueva antes), generando con `alembic revision --autogenerate` contra una SQLite vacía usada solo como "pizarra en blanco" (truco de proceso, nunca aplicado al repo real) el `create_table`/`drop_table` de las 31 tablas base de los modelos actuales (excluyendo `uploaded_files`, que ya la crea la siguiente migración `fd8e2c1a4b5f` en la cadena), corrigiendo a mano las dos traducciones incorrectas de SQLite (`sa.UUID()` → `postgresql.UUID(as_uuid=True)`; `astext_type=Text()` → `astext_type=sa.Text()`). Verificado de punta a punta con una SQLite nueva: `upgrade head` → `downgrade base` → `upgrade head` sin errores (shims de verificación solo fuera del repo para dos piezas Postgres-específicas — `JSONB`, `CREATE EXTENSION` — que SQLite no soporta nativamente).

De paso se corrigieron dos bugs reales que habrían dejado ciego al autogenerate: `backend/app/models/__init__.py` no importaba `User` ni `AuditLog`, y `backend/migrations/env.py` no importaba `c2_graph.py` ni `external_event.py` — se reemplazó la lista manual de submódulos en `env.py` por `import app.models` (el paquete completo).

Sobre el SQL suelto fuera de la cadena de Alembic (`backend/migrations/001_add_audit_and_hash_columns.sql`): tras verificar (sección 19, grep en todo el repo) que está muerto en el flujo real de despliegue (solo documentado como comando manual en `backend/migrations/README.md`, nunca invocado desde `run.sh`/`Dockerfile`/`docker-compose.yml`/CI) y que su contenido es redundante con los modelos actuales (ya cubierto por el `create_table` de la baseline reescrita), se decidió **conservarlo con un comentario de cabecera de legado/superseded**, en vez de borrarlo o integrarlo formalmente a la cadena de Alembic.

No se decidió (sigue pendiente, explícitamente documentado en `PW-I04`) reemplazar `create_all()` por Alembic como mecanismo de bootstrap real de despliegue — Alembic queda como capa que ahora sí *puede* bootstrapear desde cero, pero `create_all()` sigue siendo lo que efectivamente corre en cada arranque.

## Alternativas consideradas

- **Insertar una migración nueva antes de la cadena existente** (opción "b" planteada explícitamente en el encargo de la tarea, según la sección 13), en vez de reescribir el archivo existente (opción "a", la elegida): descartada porque habría requerido renumerar/insertar en medio de la cadena, y porque nadie depende de un historial real de `alembic_version` que proteger — Alembic nunca corrió en producción, así que no hay instalaciones existentes cuyo historial de versiones haya que preservar intacto.
- **Reincorporar los `alter_column`/`drop_index`/`create_index` originales después del nuevo `create_table`**: probada explícitamente y descartada porque rompe — varios `create_index` del bloque viejo chocan por nombre con índices que el `create_table` nuevo ya deja creados, y varios `drop_index`/`drop_constraint` apuntan a objetos (nombres pre-rename, una FK que ya no existe en el modelo actual) que el `create_table` nuevo nunca crea.
- **Abandonar Alembic por completo** (dado que `create_all()` ya cumple la función real en despliegue) en vez de arreglar la baseline: no se adoptó — Alembic sigue siendo necesario para evolucionar el esquema de forma controlada después del bootstrap inicial (algo que `create_all()` no hace: no gestiona cambios incrementales sobre una base ya poblada), y el job de CI `backend-migration-test` (sección 10) ya dependía de que Alembic funcionara desde cero.
- **Abandonar `create_all()` y migrar el bootstrap real de despliegue a `alembic upgrade head`** ya en esta ronda: considerada implícitamente como el paso lógico siguiente pero no ejecutada — es una decisión de mayor alcance (tocar `Dockerfile`/`docker-compose.yml`/`run.sh`) que el alcance mínimo de `PW-I04` dejó fuera, documentada explícitamente como pendiente en el propio ítem.
- **Borrar `001_add_audit_and_hash_columns.sql`** en vez de conservarlo comentado: descartado por la regla general del proyecto de "no borrar un script de BD sin certeza absoluta" — se prefirió dejar constancia explícita de que es legado inofensivo (`IF NOT EXISTS`) sobre eliminar evidencia histórica.

## Consecuencias

**Positivas:**
- `alembic upgrade head` ya no falla por "relation does not exist" sobre una base vacía (verificado con SQLite); la cadena de migraciones queda, por primera vez, capaz de reconstruir el esquema completo desde cero.
- Se corrigieron dos bugs reales independientes del problema de la baseline (`app/models/__init__.py` y `env.py` ciegos a `User`/`AuditLog`/`c2_graph`/`external_event`), que habrían afectado a cualquier futuro uso de `--autogenerate`.
- El SQL legado queda documentado en vez de ser una trampa silenciosa para quien lo encuentre sin contexto.

**Negativas / trade-offs, incluyendo qué queda pendiente:**
- La verificación completa fue contra SQLite, no contra PostgreSQL real (sin Docker disponible en el entorno de la ronda) — tipos/sintaxis Postgres-específicos más allá de los dos ya identificados (`UUID`, `JSONB`) podrían comportarse distinto; la confirmación definitiva depende del job `backend-migration-test` de CI corriendo contra Postgres real.
- El job `backend-migration-test` sigue en `continue-on-error: true` — `PW-I04` no se cierra hasta que ese job pase realmente en un run de CI real, lo cual no se pudo forzar desde el entorno de desarrollo donde se hizo este trabajo.
- Sigue sin decidirse formalmente si Alembic reemplaza a `create_all()` como mecanismo de bootstrap de despliegue, o si queda documentado que `create_all()` es la fuente de verdad real y Alembic solo sirve para migraciones incrementales futuras — ambigüedad que puede confundir a quien no haya leído este ADR ni la nota de avance de `PW-I04`.
- `001_add_audit_and_hash_columns.sql` sigue existiendo fuera de la cadena de Alembic, con su propio juego de nombres de índice (p. ej. `idx_events_content_hash` vs `ix_events_content_hash`) — una fuente potencial de confusión si alguien lo ejecutara manualmente sin leer el comentario de cabecera.
