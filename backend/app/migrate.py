import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy import text
from app.core.database import engine, Base
from app.utils.coords import resolve_coords


def run_migration():
    with engine.connect() as conn:
        print("Running migrations...")

        with conn.begin():
            # Create new C2 tables
            print("Creating C2 enhanced tables...")
            try:
                from app.models.c2_graph import (
                    Entity, EntityMention, RelationshipEdge,
                    CorrelationGroup, CampaignDetectionResult, DecisionLog,
                )
                Base.metadata.create_all(bind=engine, tables=[
                    Entity.__table__, EntityMention.__table__,
                    RelationshipEdge.__table__, CorrelationGroup.__table__,
                    CampaignDetectionResult.__table__, DecisionLog.__table__,
                ])
                print("  + C2 graph tables created")
            except Exception as e:
                print(f"  ~ C2 tables may already exist: {e}")

            # Create external_events table
            print("Creating external_events table...")
            try:
                from app.models.external_event import ExternalEvent
                Base.metadata.create_all(bind=engine, tables=[ExternalEvent.__table__])
                print("  + external_events table created")
            except Exception as e:
                print(f"  ~ external_events table may already exist: {e}")

            # Legacy migration steps
            steps = [
                ("events.spike_score", """ALTER TABLE events ADD COLUMN IF NOT EXISTS spike_score FLOAT DEFAULT 0.0"""),
                ("events.is_spike_tmp", """ALTER TABLE events ADD COLUMN IF NOT EXISTS is_spike_tmp BOOLEAN DEFAULT FALSE"""),
                ("events.is_spike (boolean migrate)", """
                    DO $$ BEGIN
                        IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='events' AND column_name='is_spike' AND data_type='integer') THEN
                            UPDATE events SET is_spike_tmp = (is_spike != 0) WHERE is_spike IS NOT NULL;
                        ELSIF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_name='events' AND column_name='is_spike' AND data_type='boolean') THEN
                            UPDATE events SET is_spike_tmp = is_spike WHERE is_spike IS NOT NULL;
                        END IF;
                    END $$;
                """),
                ("events.drop_old_is_spike", """ALTER TABLE events DROP COLUMN IF EXISTS is_spike"""),
                ("events.rename_is_spike_tmp", """ALTER TABLE events RENAME COLUMN is_spike_tmp TO is_spike"""),
                ("alerts table", """
                    CREATE TABLE IF NOT EXISTS alerts (
                        id SERIAL PRIMARY KEY,
                        event_id INTEGER,
                        severity VARCHAR,
                        message TEXT,
                        risk_score FLOAT,
                        status VARCHAR DEFAULT 'active',
                        created_at TIMESTAMP DEFAULT NOW(),
                        reviewed_at TIMESTAMP
                    )
                """),
                ("events.region", """ALTER TABLE events ADD COLUMN IF NOT EXISTS region VARCHAR"""),
                ("events.district", """ALTER TABLE events ADD COLUMN IF NOT EXISTS district VARCHAR"""),
                # New fields for incidents
                ("incidents.duplicate_fields", """
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS duplicate_probability FLOAT DEFAULT 0.0;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS canonical_incident_id UUID;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS is_duplicate BOOLEAN DEFAULT FALSE;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS risk_summary TEXT;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS recommendation TEXT;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS operational_impact VARCHAR;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS escalation_probability FLOAT DEFAULT 0.0;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS department VARCHAR;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS address_ref VARCHAR;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS detection_date TIMESTAMP;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS occurrence_date TIMESTAMP;
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS category VARCHAR;
                """),
                # Indexes for performance
                ("incidents.risk_idx", """
                    CREATE INDEX IF NOT EXISTS idx_cop_incidents_risk_score ON cop_incidents (risk_score DESC);
                """),
                ("incidents.severity_idx", """
                    CREATE INDEX IF NOT EXISTS idx_cop_incidents_severity_risk ON cop_incidents (severity, risk_score DESC);
                """),
                ("incidents.geo_idx", """
                    CREATE INDEX IF NOT EXISTS idx_cop_incidents_location ON cop_incidents (lat, lng);
                """),
                ("incidents.updated_idx", """
                    CREATE INDEX IF NOT EXISTS idx_cop_incidents_updated ON cop_incidents (updated_at DESC);
                """),
                # Entity indexes
                ("entities_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_entities_type_name ON c2_entities (entity_type, name);
                    CREATE INDEX IF NOT EXISTS idx_c2_entities_normalized ON c2_entities (normalized_name);
                """),
                ("entity_mentions_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_entity_mentions_entity ON c2_entity_mentions (entity_id);
                    CREATE INDEX IF NOT EXISTS idx_c2_entity_mentions_incident ON c2_entity_mentions (incident_id);
                """),
                ("relationships_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_relationships_source ON c2_relationship_edges (source_entity_id);
                    CREATE INDEX IF NOT EXISTS idx_c2_relationships_target ON c2_relationship_edges (target_entity_id);
                    CREATE INDEX IF NOT EXISTS idx_c2_relationships_type ON c2_relationship_edges (relationship_type);
                """),
                ("correlation_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_correlation_score ON c2_correlation_groups (correlation_score DESC);
                    CREATE INDEX IF NOT EXISTS idx_c2_correlation_consolidated ON c2_correlation_groups (is_consolidated);
                """),
                ("campaign_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_campaigns_score ON c2_campaign_detections (coordinated_behavior_score DESC);
                """),
                ("decision_log_idx", """
                    CREATE INDEX IF NOT EXISTS idx_c2_decisions_incident ON c2_decision_logs (incident_id);
                    CREATE INDEX IF NOT EXISTS idx_c2_decisions_type ON c2_decision_logs (decision_type);
                """),
                # PostGIS extension
                ("postgis", """
                    CREATE EXTENSION IF NOT EXISTS postgis;
                """),
                ("postgis_geometry", """
                    ALTER TABLE cop_incidents ADD COLUMN IF NOT EXISTS geom_geometry geometry(Point, 4326);
                """),
                ("cop_incidents_geom_idx", """
                    CREATE INDEX IF NOT EXISTS idx_cop_incidents_geom ON cop_incidents USING GIST (geom_geometry);
                """),
                # OperationalLayer new fields
                ("op_layers.render_type", """
                    ALTER TABLE cop_operational_layers ADD COLUMN IF NOT EXISTS render_type VARCHAR DEFAULT 'marker';
                """),
                ("op_layers.style_config", """
                    ALTER TABLE cop_operational_layers ADD COLUMN IF NOT EXISTS style_config JSONB;
                """),
            ]

            for label, sql in steps:
                try:
                    conn.execute(text(sql))
                    print(f"  + {label}")
                except Exception as e:
                    print(f"  ~ {label} skipped: {e}")

        print("Migrations complete.")


def backfill_coords():
    """Backfill lat/lng for existing events with null coordinates."""
    from app.core.database import SessionLocal
    from app.models.event import Event

    db = SessionLocal()
    try:
        events = db.query(Event).filter(Event.lat.is_(None) | Event.lng.is_(None)).all()
        updated = 0
        for event in events:
            lat, lng = resolve_coords(region=event.region, district=event.district, location=event.location)
            if lat is not None and lng is not None:
                event.lat = lat
                event.lng = lng
                updated += 1
        if updated:
            db.commit()
            print(f"  + {updated} events backfilled with coordinates")
        else:
            print("  ~ No events needed coordinate backfill")
    except Exception as e:
        db.rollback()
        print(f"  ~ Coordinate backfill skipped: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    run_migration()
    backfill_coords()
