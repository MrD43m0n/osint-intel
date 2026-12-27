"""sesiones del estudio: participantes, sesiones y filas de las fichas F-01, F-02 y F-03

Revision ID: f1a6c2d8b903
Revises: e8b4f2c9a1d7
Create Date: 2026-12-27 12:00:00.000000

Un participante ejecuta un ejercicio en una fase. Una sesión no anulada es única por
(plantilla, versión, fase, participante); esa unicidad es un índice parcial de PostgreSQL.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f1a6c2d8b903"
down_revision: Union[str, None] = "e8b4f2c9a1d7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "study_participants",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("codigo", sa.String(10), nullable=False),
        sa.Column("perfil", sa.String(12), nullable=False),
        sa.Column("grado", sa.String(40), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("creado_en", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_study_participants_id", "study_participants", ["id"])
    op.create_index("ix_study_participants_codigo", "study_participants", ["codigo"], unique=True)

    op.create_table(
        "study_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(), sa.ForeignKey("study_exercise_templates.id"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("fase", sa.String(10), nullable=False),
        sa.Column("participante_codigo", sa.String(10), sa.ForeignKey("study_participants.codigo"), nullable=False),
        sa.Column("oficial_codigo", sa.String(10), sa.ForeignKey("study_participants.codigo"), nullable=True),
        sa.Column("observador", sa.String(120), nullable=True),
        sa.Column("modo_captura", sa.String(10), nullable=False),
        sa.Column("inicio", sa.DateTime(), nullable=True),
        sa.Column("fin", sa.DateTime(), nullable=True),
        sa.Column("estado", sa.String(12), nullable=False),
        sa.Column("demo", sa.Boolean(), nullable=False),
        sa.Column("region", sa.String(20), nullable=True),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("creado_en", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_study_sessions_id", "study_sessions", ["id"])
    op.create_index("ix_study_sessions_template_id", "study_sessions", ["template_id"])
    op.create_index("ix_study_sessions_fase", "study_sessions", ["fase"])
    op.create_index("ix_study_sessions_participante_codigo", "study_sessions", ["participante_codigo"])
    op.create_index("ix_study_sessions_oficial_codigo", "study_sessions", ["oficial_codigo"])
    op.create_index("ix_study_sessions_estado", "study_sessions", ["estado"])
    op.create_index(
        "uq_study_session_activa", "study_sessions",
        ["template_id", "version", "fase", "participante_codigo"],
        unique=True, postgresql_where=sa.text("estado <> 'anulada'"),
    )

    op.create_table(
        "study_session_tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_task_id", sa.Integer(), sa.ForeignKey("study_template_tasks.id"), nullable=False),
        sa.Column("inicio", sa.DateTime(), nullable=True),
        sa.Column("fin", sa.DateTime(), nullable=True),
        sa.Column("duracion_seg", sa.Integer(), nullable=True),
        sa.Column("evaluacion_auto", sa.String(16), nullable=False),
        sa.Column("detalle_evaluacion", sa.JSON(), nullable=True),
        sa.Column("correcta_final", sa.Boolean(), nullable=True),
        sa.Column("anulada_por_observador", sa.Boolean(), nullable=False),
        sa.Column("motivo_anulacion", sa.Text(), nullable=True),
        sa.Column("motivo_correccion", sa.Text(), nullable=True),
        sa.Column("artefactos", sa.JSON(), nullable=True),
        sa.Column("estado", sa.String(14), nullable=False),
        sa.UniqueConstraint("session_id", "template_task_id", name="uq_study_session_task"),
    )
    op.create_index("ix_study_session_tasks_id", "study_session_tasks", ["id"])
    op.create_index("ix_study_session_tasks_session_id", "study_session_tasks", ["session_id"])
    op.create_index("ix_study_session_tasks_template_task_id", "study_session_tasks", ["template_task_id"])

    op.create_table(
        "study_session_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_record_id", sa.Integer(), sa.ForeignKey("study_template_required_records.id"),
                  nullable=False),
        sa.Column("integrado_auto", sa.Boolean(), nullable=True),
        sa.Column("integrado_final", sa.Boolean(), nullable=True),
        sa.Column("detalle", sa.JSON(), nullable=True),
        sa.Column("motivo_correccion", sa.Text(), nullable=True),
        sa.UniqueConstraint("session_id", "template_record_id", name="uq_study_session_record"),
    )
    op.create_index("ix_study_session_records_id", "study_session_records", ["id"])
    op.create_index("ix_study_session_records_session_id", "study_session_records", ["session_id"])
    op.create_index("ix_study_session_records_template_record_id", "study_session_records",
                    ["template_record_id"])

    op.create_table(
        "study_session_infos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_id", sa.Integer(), sa.ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("template_info_id", sa.Integer(), sa.ForeignKey("study_template_required_infos.id"),
                  nullable=False),
        sa.Column("disponible_en", sa.DateTime(), nullable=True),
        sa.Column("minuto_disponible", sa.Numeric(12, 4), nullable=True),
        sa.Column("a_tiempo", sa.Boolean(), nullable=True),
        sa.Column("confirmado_por", sa.String(120), nullable=True),
        sa.UniqueConstraint("session_id", "template_info_id", name="uq_study_session_info"),
    )
    op.create_index("ix_study_session_infos_id", "study_session_infos", ["id"])
    op.create_index("ix_study_session_infos_session_id", "study_session_infos", ["session_id"])
    op.create_index("ix_study_session_infos_template_info_id", "study_session_infos", ["template_info_id"])


def downgrade() -> None:
    op.drop_index("ix_study_session_infos_template_info_id", table_name="study_session_infos")
    op.drop_index("ix_study_session_infos_session_id", table_name="study_session_infos")
    op.drop_index("ix_study_session_infos_id", table_name="study_session_infos")
    op.drop_table("study_session_infos")
    op.drop_index("ix_study_session_records_template_record_id", table_name="study_session_records")
    op.drop_index("ix_study_session_records_session_id", table_name="study_session_records")
    op.drop_index("ix_study_session_records_id", table_name="study_session_records")
    op.drop_table("study_session_records")
    op.drop_index("ix_study_session_tasks_template_task_id", table_name="study_session_tasks")
    op.drop_index("ix_study_session_tasks_session_id", table_name="study_session_tasks")
    op.drop_index("ix_study_session_tasks_id", table_name="study_session_tasks")
    op.drop_table("study_session_tasks")
    op.drop_index("uq_study_session_activa", table_name="study_sessions")
    op.drop_index("ix_study_sessions_estado", table_name="study_sessions")
    op.drop_index("ix_study_sessions_oficial_codigo", table_name="study_sessions")
    op.drop_index("ix_study_sessions_participante_codigo", table_name="study_sessions")
    op.drop_index("ix_study_sessions_fase", table_name="study_sessions")
    op.drop_index("ix_study_sessions_template_id", table_name="study_sessions")
    op.drop_index("ix_study_sessions_id", table_name="study_sessions")
    op.drop_table("study_sessions")
    op.drop_index("ix_study_participants_codigo", table_name="study_participants")
    op.drop_index("ix_study_participants_id", table_name="study_participants")
    op.drop_table("study_participants")
