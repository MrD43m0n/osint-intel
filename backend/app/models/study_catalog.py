"""Catálogo de ejercicios del estudio: plantillas versionadas y sus partes.

Una plantilla (versión congelada o en borrador) es idéntica para todos los participantes. Las sesiones
(etapa 3) apuntan a una plantilla y a una versión concreta, de modo que pretest y postest se comparan
siempre con el mismo contenido.
"""
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.utils.time_utils import utcnow


class StudyTemplate(Base):
    __tablename__ = "study_exercise_templates"
    __table_args__ = (UniqueConstraint("codigo", "version", name="uq_study_template_codigo_version"),)

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    titulo = Column(String(200), nullable=False, default="")
    escenario = Column(Text, nullable=False, default="")
    estado = Column(String(12), nullable=False, default="borrador", index=True)  # borrador | revisado | congelado
    revisado_por = Column(String(120), nullable=True)
    fecha_revision = Column(DateTime, nullable=True)
    creado_en = Column(DateTime, default=utcnow)

    tareas = relationship("StudyTemplateTask", back_populates="plantilla",
                          cascade="all, delete-orphan", order_by="StudyTemplateTask.orden")
    semillas = relationship("StudyTemplateSeed", back_populates="plantilla",
                            cascade="all, delete-orphan", order_by="StudyTemplateSeed.id")
    registros = relationship("StudyTemplateRecord", back_populates="plantilla",
                             cascade="all, delete-orphan", order_by="StudyTemplateRecord.id")
    informaciones = relationship("StudyTemplateInfo", back_populates="plantilla",
                                 cascade="all, delete-orphan", order_by="StudyTemplateInfo.id")


class StudyTemplateTask(Base):
    __tablename__ = "study_template_tasks"
    __table_args__ = (UniqueConstraint("template_id", "orden", name="uq_study_template_task_orden"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    orden = Column(Integer, nullable=False)
    tipo = Column(String(20), nullable=False)          # registro | actualizacion | consulta
    perfil = Column(String(20), nullable=False)        # operador | oficial
    instruccion = Column(Text, nullable=False)
    clave_respuesta = Column(JSON, nullable=False)
    # Ejercicios hechos en la plataforma: módulo donde se resuelve, acción que se evalúa y guía de uso.
    # En las versiones antiguas (evaluadas por IDs declarados a mano) quedan en NULL.
    modulo = Column(String(20), nullable=True)
    accion = Column(String(30), nullable=True)
    guia = Column(Text, nullable=True)

    plantilla = relationship("StudyTemplate", back_populates="tareas")


class StudyTemplateSeed(Base):
    """Dato semilla: reporte, nota o dato abierto simulado que el ejercicio pone a disposición."""
    __tablename__ = "study_template_seed_records"
    __table_args__ = (UniqueConstraint("template_id", "clave", name="uq_study_template_seed_clave"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    clave = Column(String(20), nullable=False)
    fuente = Column(String(120), nullable=False)
    tipo = Column(String(20), nullable=False)          # reporte | nota | dato_abierto
    contenido = Column(Text, nullable=False)
    # Módulo de la plataforma que muestra la semilla y los datos con que se carga.
    modulo = Column(String(20), nullable=True)
    datos = Column(JSON, nullable=True)

    plantilla = relationship("StudyTemplate", back_populates="semillas")


class StudyTemplateRecord(Base):
    """Registro requerido (lista de cotejo F-02): qué debe quedar integrado en el repositorio."""
    __tablename__ = "study_template_required_records"
    __table_args__ = (UniqueConstraint("template_id", "clave", name="uq_study_template_record_clave"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    clave = Column(String(20), nullable=False)
    descripcion = Column(String(300), nullable=False)
    fuente_origen = Column(String(120), nullable=False)
    criterio = Column(JSON, nullable=False)

    plantilla = relationship("StudyTemplate", back_populates="registros")


class StudyTemplateInfo(Base):
    """Información requerida para decidir (lista de cotejo F-03) y su plazo en minutos."""
    __tablename__ = "study_template_required_infos"
    __table_args__ = (UniqueConstraint("template_id", "clave", name="uq_study_template_info_clave"),)

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    clave = Column(String(20), nullable=False)
    descripcion = Column(String(300), nullable=False)
    plazo_min = Column(Float, nullable=False)
    evidencia = Column(JSON, nullable=True)  # acción que demuestra que la información está disponible

    plantilla = relationship("StudyTemplate", back_populates="informaciones")
