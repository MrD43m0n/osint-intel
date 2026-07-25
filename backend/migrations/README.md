# Migraciones de base de datos

Ejecutar en orden:

```bash
docker exec -i osint_db psql -U osint -d osint_db < backend/migrations/001_add_audit_and_hash_columns.sql
```

## 001 - Fase 3+4: Audit + Hash + Indexes

- `audit_logs`: +`correlation_id`, +`outcome`
- `events`: +`content_hash`, +`pipeline_trace_id`, composite index `idx_events_spike_risk`
- `raw_items`: +`content_hash`, +`pipeline_trace_id`
- `cop_incidents`: composite indexes `idx_incidents_status_risk`, `idx_incidents_type_status`
