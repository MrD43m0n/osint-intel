-- OSINT Intel: Migración de esquema para Fase 3+4
-- Añade columnas faltantes e índices compuestos
--
-- [LEGADO / SUPERSEDED - ver PW-I04 en docs/audit/20_PENDING_WORK.md]
-- Este script SQL manual vive fuera de la cadena de Alembic y nadie lo ejecuta
-- de forma automática (no aparece en run.sh, Dockerfile, docker-compose.yml ni
-- en CI; solo se documenta como comando manual en backend/migrations/README.md).
-- Desde la corrección de PW-I04, todas las columnas e índices que crea aquí
-- (content_hash/pipeline_trace_id en events y raw_items, correlation_id/outcome
-- en audit_logs, e índices compuestos de cop_incidents) ya están definidos en
-- los modelos actuales (app/models/event.py, raw_item.py, audit_log.py, cop.py)
-- y por tanto ya forman parte del create_table de la migración baseline
-- backend/migrations/versions/71175197a3d9_initial_schema.py.
-- Se conserva solo como referencia histórica; todo su contenido usa
-- "IF NOT EXISTS", así que ejecutarlo contra una BD ya bootstrapeada con la
-- baseline actual es un no-op inocuo, pero no es necesario ejecutarlo.

-- 1. audit_logs: correlation_id + outcome
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS correlation_id VARCHAR;
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS outcome VARCHAR;

-- 2. events: content_hash + pipeline_trace_id
ALTER TABLE events ADD COLUMN IF NOT EXISTS content_hash VARCHAR;
ALTER TABLE events ADD COLUMN IF NOT EXISTS pipeline_trace_id VARCHAR;

-- 3. raw_items: content_hash + pipeline_trace_id
ALTER TABLE raw_items ADD COLUMN IF NOT EXISTS content_hash VARCHAR;
ALTER TABLE raw_items ADD COLUMN IF NOT EXISTS pipeline_trace_id VARCHAR;

-- 4. Índices compuestos (Fase 4)
CREATE INDEX IF NOT EXISTS idx_events_spike_risk ON events (is_spike, risk_score);
CREATE INDEX IF NOT EXISTS idx_events_content_hash ON events (content_hash);
CREATE INDEX IF NOT EXISTS idx_raw_items_content_hash ON raw_items (content_hash);
CREATE INDEX IF NOT EXISTS idx_audit_logs_correlation ON audit_logs (correlation_id);

-- 5. cop_incidents: composite indexes
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.tables WHERE table_name = 'cop_incidents') THEN
        CREATE INDEX IF NOT EXISTS idx_incidents_status_risk ON cop_incidents (status, risk_score);
        CREATE INDEX IF NOT EXISTS idx_incidents_type_status ON cop_incidents (incident_type, status);
    END IF;
END $$;
