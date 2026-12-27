"""ejercicios del estudio hechos en la plataforma: escenario, acciones y vínculo con usuarios

Revision ID: b8d2f4a6c913
Revises: a7c5e1d9f302
Create Date: 2026-12-27 18:00:00.000000

Solo toca tablas study_*. Las columnas nuevas admiten NULL: las plantillas y sesiones previas siguen valiendo.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b8d2f4a6c913"
down_revision: Union[str, None] = "a7c5e1d9f302"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("study_template_tasks", sa.Column("modulo", sa.String(length=20), nullable=True))
    op.add_column("study_template_tasks", sa.Column("accion", sa.String(length=30), nullable=True))
    op.add_column("study_template_tasks", sa.Column("guia", sa.Text(), nullable=True))
    op.add_column("study_template_seed_records", sa.Column("modulo", sa.String(length=20), nullable=True))
    op.add_column("study_template_seed_records", sa.Column("datos", sa.JSON(), nullable=True))
    op.add_column("study_template_required_infos", sa.Column("evidencia", sa.JSON(), nullable=True))
    op.add_column("study_participants", sa.Column("usuario_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_study_participants_usuario", "study_participants", "users",
                          ["usuario_id"], ["id"], ondelete="SET NULL")
    op.create_unique_constraint("uq_study_participants_usuario", "study_participants", ["usuario_id"])
    op.add_column("study_sessions", sa.Column("escenario_ids", sa.JSON(), nullable=True))
    op.add_column("study_sessions", sa.Column("evidencia", sa.JSON(), nullable=True))
    op.add_column("study_sessions", sa.Column("captura_fallida", sa.Boolean(), nullable=False,
                                              server_default=sa.false()))
    op.add_column("study_session_infos", sa.Column("motivo_correccion", sa.Text(), nullable=True))
    op.create_index("uq_study_session_en_curso", "study_sessions", ["modo_captura"], unique=True,
                    postgresql_where=sa.text("estado = 'en_curso' AND modo_captura = 'sistema'"))
    op.create_table(
        "study_platform_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("session_task_id", sa.Integer(), nullable=True),
        sa.Column("usuario", sa.String(length=120), nullable=False),
        sa.Column("accion", sa.String(length=30), nullable=False),
        sa.Column("metodo", sa.String(length=10), nullable=False),
        sa.Column("ruta", sa.String(length=300), nullable=False),
        sa.Column("parametros", sa.JSON(), nullable=False),
        sa.Column("objeto_id", sa.String(length=64), nullable=True),
        sa.Column("codigo_http", sa.Integer(), nullable=False),
        sa.Column("creado_en", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["study_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_task_id"], ["study_session_tasks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_study_platform_events_id"), "study_platform_events", ["id"], unique=False)
    op.create_index(op.f("ix_study_platform_events_session_id"), "study_platform_events", ["session_id"],
                    unique=False)


def downgrade() -> None:
    op.drop_table("study_platform_events")
    op.drop_index("uq_study_session_en_curso", table_name="study_sessions")
    op.drop_column("study_session_infos", "motivo_correccion")
    op.drop_column("study_sessions", "captura_fallida")
    op.drop_column("study_sessions", "evidencia")
    op.drop_column("study_sessions", "escenario_ids")
    op.drop_constraint("uq_study_participants_usuario", "study_participants", type_="unique")
    op.drop_constraint("fk_study_participants_usuario", "study_participants", type_="foreignkey")
    op.drop_column("study_participants", "usuario_id")
    op.drop_column("study_template_required_infos", "evidencia")
    op.drop_column("study_template_seed_records", "datos")
    op.drop_column("study_template_seed_records", "modulo")
    op.drop_column("study_template_tasks", "guia")
    op.drop_column("study_template_tasks", "accion")
    op.drop_column("study_template_tasks", "modulo")
