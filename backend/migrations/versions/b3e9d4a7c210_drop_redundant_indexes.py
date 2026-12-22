"""drop redundant indexes (PR-47)

Revision ID: b3e9d4a7c210
Revises: fd8e2c1a4b5f
Create Date: 2026-12-22 12:00:00.000000

Elimina 10 índices que no aportan nada:
- 4 ``ix_*_id`` que duplican la clave primaria;
- 6 índices de una columna cuyo primer campo ya lo cubre un índice compuesto o una
  restricción única (idx_incidents_status_risk, idx_incidents_type_status,
  idx_events_type_risk, idx_events_location_type, idx_events_risk_updated,
  uq_external_source_id).

Las búsquedas por esas columnas siguen usando el índice compuesto. Los índices de escritura
se reducen, que es lo que pesa en las tablas con ingesta continua.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "b3e9d4a7c210"
down_revision: Union[str, None] = "fd8e2c1a4b5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (nombre, tabla, columna)
REDUNDANT_INDEXES = (
    ("ix_cop_incidents_id", "cop_incidents", "id"),
    ("ix_events_id", "events", "id"),
    ("ix_users_id", "users", "id"),
    ("ix_raw_items_id", "raw_items", "id"),
    ("ix_cop_incidents_status", "cop_incidents", "status"),
    ("ix_cop_incidents_incident_type", "cop_incidents", "incident_type"),
    ("ix_events_type", "events", "type"),
    ("ix_events_location", "events", "location"),
    ("ix_events_risk_level", "events", "risk_level"),
    ("ix_external_events_source", "external_events", "source"),
)


def upgrade() -> None:
    for name, _table, _column in REDUNDANT_INDEXES:
        op.execute(f"DROP INDEX IF EXISTS {name}")


def downgrade() -> None:
    for name, table, column in REDUNDANT_INDEXES:
        op.execute(f"CREATE INDEX IF NOT EXISTS {name} ON {table} ({column})")
