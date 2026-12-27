"""catálogo de plantillas de ejercicios del estudio (tesis)

Revision ID: e8b4f2c9a1d7
Revises: c4f1a8e2d931
Create Date: 2026-12-27 10:00:00.000000

Crea las plantillas versionadas de los ejercicios simulados y sus partes: tareas, datos semilla,
registros requeridos (F-02) e información requerida (F-03). Sin datos: la carga la hace
`python -m app.scripts.load_study_exercises`.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e8b4f2c9a1d7"
down_revision: Union[str, None] = "c4f1a8e2d931"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "study_exercise_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(10), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("escenario", sa.Text(), nullable=False),
        sa.Column("estado", sa.String(12), nullable=False),
        sa.Column("revisado_por", sa.String(120), nullable=True),
        sa.Column("fecha_revision", sa.DateTime(), nullable=True),
        sa.Column("creado_en", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("codigo", "version", name="uq_study_template_codigo_version"),
    )
    op.create_index("ix_study_exercise_templates_id", "study_exercise_templates", ["id"])
    op.create_index("ix_study_exercise_templates_codigo", "study_exercise_templates", ["codigo"])
    op.create_index("ix_study_exercise_templates_estado", "study_exercise_templates", ["estado"])

    op.create_table(
        "study_template_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(),
                  sa.ForeignKey("study_exercise_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("orden", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("perfil", sa.String(20), nullable=False),
        sa.Column("instruccion", sa.Text(), nullable=False),
        sa.Column("clave_respuesta", sa.JSON(), nullable=False),
        sa.UniqueConstraint("template_id", "orden", name="uq_study_template_task_orden"),
    )
    op.create_index("ix_study_template_tasks_id", "study_template_tasks", ["id"])
    op.create_index("ix_study_template_tasks_template_id", "study_template_tasks", ["template_id"])

    op.create_table(
        "study_template_seed_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(),
                  sa.ForeignKey("study_exercise_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clave", sa.String(20), nullable=False),
        sa.Column("fuente", sa.String(120), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.UniqueConstraint("template_id", "clave", name="uq_study_template_seed_clave"),
    )
    op.create_index("ix_study_template_seed_records_id", "study_template_seed_records", ["id"])
    op.create_index("ix_study_template_seed_records_template_id", "study_template_seed_records", ["template_id"])

    op.create_table(
        "study_template_required_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(),
                  sa.ForeignKey("study_exercise_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clave", sa.String(20), nullable=False),
        sa.Column("descripcion", sa.String(300), nullable=False),
        sa.Column("fuente_origen", sa.String(120), nullable=False),
        sa.Column("criterio", sa.JSON(), nullable=False),
        sa.UniqueConstraint("template_id", "clave", name="uq_study_template_record_clave"),
    )
    op.create_index("ix_study_template_required_records_id", "study_template_required_records", ["id"])
    op.create_index("ix_study_template_required_records_template_id", "study_template_required_records",
                    ["template_id"])

    op.create_table(
        "study_template_required_infos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(),
                  sa.ForeignKey("study_exercise_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("clave", sa.String(20), nullable=False),
        sa.Column("descripcion", sa.String(300), nullable=False),
        sa.Column("plazo_min", sa.Float(), nullable=False),
        sa.UniqueConstraint("template_id", "clave", name="uq_study_template_info_clave"),
    )
    op.create_index("ix_study_template_required_infos_id", "study_template_required_infos", ["id"])
    op.create_index("ix_study_template_required_infos_template_id", "study_template_required_infos",
                    ["template_id"])


def downgrade() -> None:
    op.drop_index("ix_study_template_required_infos_template_id", table_name="study_template_required_infos")
    op.drop_index("ix_study_template_required_infos_id", table_name="study_template_required_infos")
    op.drop_table("study_template_required_infos")
    op.drop_index("ix_study_template_required_records_template_id",
                  table_name="study_template_required_records")
    op.drop_index("ix_study_template_required_records_id", table_name="study_template_required_records")
    op.drop_table("study_template_required_records")
    op.drop_index("ix_study_template_seed_records_template_id", table_name="study_template_seed_records")
    op.drop_index("ix_study_template_seed_records_id", table_name="study_template_seed_records")
    op.drop_table("study_template_seed_records")
    op.drop_index("ix_study_template_tasks_template_id", table_name="study_template_tasks")
    op.drop_index("ix_study_template_tasks_id", table_name="study_template_tasks")
    op.drop_table("study_template_tasks")
    op.drop_index("ix_study_exercise_templates_estado", table_name="study_exercise_templates")
    op.drop_index("ix_study_exercise_templates_codigo", table_name="study_exercise_templates")
    op.drop_index("ix_study_exercise_templates_id", table_name="study_exercise_templates")
    op.drop_table("study_exercise_templates")
