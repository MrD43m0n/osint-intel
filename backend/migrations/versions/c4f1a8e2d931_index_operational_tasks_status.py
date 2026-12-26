"""indice compuesto en cop_operational_tasks (status, priority) (PERF-7)

Revision ID: c4f1a8e2d931
Revises: b3e9d4a7c210
Create Date: 2026-12-24 12:00:00.000000

El filtro de tareas por estado y prioridad hacía Seq Scan en cop_operational_tasks.
Este índice compuesto lo cubre. No cambia datos ni columnas.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "c4f1a8e2d931"
down_revision: Union[str, None] = "b3e9d4a7c210"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

INDEX_NAME = "ix_cop_operational_tasks_status_priority"


def upgrade() -> None:
    op.create_index(INDEX_NAME, "cop_operational_tasks", ["status", "priority"])


def downgrade() -> None:
    op.drop_index(INDEX_NAME, table_name="cop_operational_tasks")
