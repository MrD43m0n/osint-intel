-- OSINT Intel: Migración de esquema para Fase 3+4
-- Añade columnas faltantes e índices compuestos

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
