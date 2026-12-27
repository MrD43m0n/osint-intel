"""Resultados oficiales del estudio: un registro por ejercicio y fase (cálculo agregado, plan 1.5)."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint

from app.core.database import Base
from app.utils.time_utils import utcnow


class StudyResult(Base):
    __tablename__ = "study_results"
    __table_args__ = (UniqueConstraint("template_id", "version", "fase", name="uq_study_result_ejercicio_fase"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    fase = Column(String(10), nullable=False)               # pretest | postest

    registro_min = Column(Numeric(12, 2), nullable=True)            # D1
    integracion_pct = Column(Numeric(12, 2), nullable=True)         # D2
    consulta_min = Column(Numeric(12, 2), nullable=True)            # D3
    disponibilidad_pct = Column(Numeric(12, 2), nullable=True)      # D4

    n_sesiones = Column(Integer, nullable=False, default=0)
    n_tareas_registro_correctas = Column(Integer, nullable=False, default=0)
    n_consultas_correctas = Column(Integer, nullable=False, default=0)
    n_tareas_incorrectas = Column(Integer, nullable=False, default=0)
    n_tareas_incompletas = Column(Integer, nullable=False, default=0)
    n_registros_requeridos = Column(Integer, nullable=False, default=0)
    n_registros_integrados = Column(Integer, nullable=False, default=0)
    n_informaciones = Column(Integer, nullable=False, default=0)
    n_informaciones_a_tiempo = Column(Integer, nullable=False, default=0)
    demo = Column(Boolean, nullable=False, default=False)
    calculado_en = Column(DateTime, default=utcnow, nullable=False)
