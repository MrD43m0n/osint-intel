"""resultados oficiales del estudio: un registro por ejercicio y fase

Revision ID: a7c5e1d9f302
Revises: f1a6c2d8b903
Create Date: 2026-12-27 15:00:00.000000

Cálculo agregado de D1 a D4 por (plantilla, versión, fase). Se recalcula al cerrar,
corregir o anular una sesión.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a7c5e1d9f302"
down_revision: Union[str, None] = "f1a6c2d8b903"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "study_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("template_id", sa.Integer(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("fase", sa.String(length=10), nullable=False),
        sa.Column("registro_min", sa.Numeric(12, 2), nullable=True),
        sa.Column("integracion_pct", sa.Numeric(12, 2), nullable=True),
        sa.Column("consulta_min", sa.Numeric(12, 2), nullable=True),
        sa.Column("disponibilidad_pct", sa.Numeric(12, 2), nullable=True),
        sa.Column("n_sesiones", sa.Integer(), nullable=False),
        sa.Column("n_tareas_registro_correctas", sa.Integer(), nullable=False),
        sa.Column("n_consultas_correctas", sa.Integer(), nullable=False),
        sa.Column("n_tareas_incorrectas", sa.Integer(), nullable=False),
        sa.Column("n_tareas_incompletas", sa.Integer(), nullable=False),
        sa.Column("n_registros_requeridos", sa.Integer(), nullable=False),
        sa.Column("n_registros_integrados", sa.Integer(), nullable=False),
        sa.Column("n_informaciones", sa.Integer(), nullable=False),
        sa.Column("n_informaciones_a_tiempo", sa.Integer(), nullable=False),
        sa.Column("demo", sa.Boolean(), nullable=False),
        sa.Column("calculado_en", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["template_id"], ["study_exercise_templates.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("template_id", "version", "fase", name="uq_study_result_ejercicio_fase"),
    )
    op.create_index(op.f("ix_study_results_id"), "study_results", ["id"], unique=False)
    op.create_index(op.f("ix_study_results_template_id"), "study_results", ["template_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_study_results_template_id"), table_name="study_results")
    op.drop_index(op.f("ix_study_results_id"), table_name="study_results")
    op.drop_table("study_results")
