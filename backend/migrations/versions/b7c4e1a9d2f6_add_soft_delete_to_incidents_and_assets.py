"""add soft delete to cop_incidents and cop_critical_assets

La migracion a3f9b2c1d7e4 dejo afuera estas dos tablas, asi que
delete_incident terminaba haciendo un DELETE fisico con ON DELETE CASCADE,
que se llevaba tambien incident_updates, evidence y sources (el historial
auditable). Se agrega deleted_at para que el borrado sea logico y reversible,
igual que en el resto de los recursos COP.

Revision ID: b7c4e1a9d2f6
Revises: a3f9b2c1d7e4
Create Date: 2026-10-02 22:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b7c4e1a9d2f6"
down_revision: Union[str, None] = "a3f9b2c1d7e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = [
    "cop_incidents",
    "cop_critical_assets",
]


def upgrade() -> None:
    for table in _TABLES:
        op.add_column(table, sa.Column("deleted_at", sa.DateTime(), nullable=True))
        op.create_index(f"ix_{table}_deleted_at", table, ["deleted_at"])


def downgrade() -> None:
    for table in _TABLES:
        op.drop_index(f"ix_{table}_deleted_at", table_name=table)
        op.drop_column(table, "deleted_at")
