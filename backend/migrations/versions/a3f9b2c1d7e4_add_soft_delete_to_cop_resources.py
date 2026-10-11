"""add soft delete columns to COP resources

Revision ID: a3f9b2c1d7e4
Revises: fd8e2c1a4b5f
Create Date: 2026-10-02 19:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a3f9b2c1d7e4"
down_revision: Union[str, None] = "fd8e2c1a4b5f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = [
    "cop_own_units",
    "cop_operational_tasks",
    "cop_decision_recommendations",
    "cop_route_impacts",
    "alerts",
    "c2_correlation_groups",
]


_UPDATED = [
    "cop_own_units",
    "cop_operational_tasks",
    "cop_decision_recommendations",
    "cop_route_impacts",
    "alerts",
]


def upgrade() -> None:
    for table in _TABLES:
        op.add_column(table, sa.Column("deleted_at", sa.DateTime(), nullable=True))
        op.create_index(f"ix_{table}_deleted_at", table, ["deleted_at"])
    for table in _UPDATED:
        op.add_column(table, sa.Column("updated_at", sa.DateTime(), nullable=True))
        op.execute(f"UPDATE {table} SET updated_at = created_at WHERE updated_at IS NULL")


def downgrade() -> None:
    for table in _UPDATED:
        op.drop_column(table, "updated_at")
    for table in _TABLES:
        op.drop_index(f"ix_{table}_deleted_at", table_name=table)
        op.drop_column(table, "deleted_at")
