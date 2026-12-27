"""Sesiones del estudio: un participante ejecuta un ejercicio en una fase (pretest o postest).

Cada sesión guarda las filas de las tres fichas de la tesis:
- F-01 (StudySessionTask): tiempos y corrección por tarea.
- F-02 (StudySessionRecord): integración de cada registro requerido.
- F-03 (StudySessionInfo): minuto en que cada información estuvo disponible.

Una sesión no anulada es única por (plantilla, versión, fase, participante): cada participante ejecuta
cada ejercicio una sola vez por fase.
"""
from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, Text, UniqueConstraint, text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.utils.time_utils import utcnow


class StudyParticipant(Base):
    """Participante del estudio. Solo se guarda su código (P01 a P10), nunca su nombre."""
    __tablename__ = "study_participants"

    id = Column(Integer, primary_key=True, index=True)
    codigo = Column(String(10), nullable=False, unique=True, index=True)
    perfil = Column(String(12), nullable=False)          # operador | oficial
    grado = Column(String(40), nullable=True)
    activo = Column(Boolean, nullable=False, default=True)
    # Usuario de la plataforma con el que ejecuta el postest: permite atribuirle sus acciones.
    usuario_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, unique=True)
    creado_en = Column(DateTime, default=utcnow)


class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        # Una sesión no anulada por participante, ejercicio y fase.
        Index(
            "uq_study_session_activa",
            "template_id", "version", "fase", "participante_codigo",
            unique=True,
            postgresql_where=text("estado <> 'anulada'"),
        ),
        # Los módulos muestran los mismos datos a todos: solo un postest en curso por instalación.
        Index(
            "uq_study_session_en_curso", "modo_captura", unique=True,
            postgresql_where=text("estado = 'en_curso' AND modo_captura = 'sistema'"),
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("study_exercise_templates.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    fase = Column(String(10), nullable=False, index=True)                         # pretest | postest
    participante_codigo = Column(String(10), ForeignKey("study_participants.codigo"), nullable=False, index=True)
    oficial_codigo = Column(String(10), ForeignKey("study_participants.codigo"), nullable=True, index=True)
    observador = Column(String(120), nullable=True)                               # usuario que abrió la sesión
    modo_captura = Column(String(10), nullable=False)                             # manual | sistema
    inicio = Column(DateTime, nullable=True)
    fin = Column(DateTime, nullable=True)
    estado = Column(String(12), nullable=False, default="preparada", index=True)  # preparada | en_curso | cerrada | anulada
    demo = Column(Boolean, nullable=False, default=False)
    region = Column(String(20), nullable=True)                                    # región ficticia propia de la sesión
    notas = Column(Text, nullable=True)
    escenario_ids = Column(JSON, nullable=True)   # clave de semilla -> {tabla, id} cargados en los módulos
    evidencia = Column(JSON, nullable=True)       # copia de las acciones y objetos, guardada al cerrar
    captura_fallida = Column(Boolean, nullable=False, default=False)
    creado_en = Column(DateTime, default=utcnow)

    plantilla = relationship("StudyTemplate")
    tareas = relationship("StudySessionTask", back_populates="sesion",
                          cascade="all, delete-orphan", order_by="StudySessionTask.id")
    registros = relationship("StudySessionRecord", back_populates="sesion",
                             cascade="all, delete-orphan", order_by="StudySessionRecord.id")
    infos = relationship("StudySessionInfo", back_populates="sesion",
                         cascade="all, delete-orphan", order_by="StudySessionInfo.id")


class StudySessionTask(Base):
    """Fila de la ficha F-01."""
    __tablename__ = "study_session_tasks"
    __table_args__ = (UniqueConstraint("session_id", "template_task_id", name="uq_study_session_task"),)

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    template_task_id = Column(Integer, ForeignKey("study_template_tasks.id"), nullable=False, index=True)
    inicio = Column(DateTime, nullable=True)
    fin = Column(DateTime, nullable=True)
    duracion_seg = Column(Integer, nullable=True)
    evaluacion_auto = Column(String(16), nullable=False, default="sin_evaluar")  # correcta | incorrecta | sin_evaluar
    detalle_evaluacion = Column(JSON, nullable=True)
    correcta_final = Column(Boolean, nullable=True)
    anulada_por_observador = Column(Boolean, nullable=False, default=False)
    motivo_anulacion = Column(Text, nullable=True)
    motivo_correccion = Column(Text, nullable=True)
    artefactos = Column(JSON, nullable=True)
    estado = Column(String(14), nullable=False, default="pendiente")  # pendiente | en_curso | completada | incompleta

    sesion = relationship("StudySession", back_populates="tareas")
    tarea_plantilla = relationship("StudyTemplateTask")


class StudySessionRecord(Base):
    """Fila de la lista de cotejo F-02."""
    __tablename__ = "study_session_records"
    __table_args__ = (UniqueConstraint("session_id", "template_record_id", name="uq_study_session_record"),)

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    template_record_id = Column(Integer, ForeignKey("study_template_required_records.id"), nullable=False, index=True)
    integrado_auto = Column(Boolean, nullable=True)
    integrado_final = Column(Boolean, nullable=True)
    detalle = Column(JSON, nullable=True)
    motivo_correccion = Column(Text, nullable=True)

    sesion = relationship("StudySession", back_populates="registros")
    registro_plantilla = relationship("StudyTemplateRecord")


class StudySessionInfo(Base):
    """Fila de la lista de cotejo F-03. `a_tiempo` es None mientras la información no tenga resultado."""
    __tablename__ = "study_session_infos"
    __table_args__ = (UniqueConstraint("session_id", "template_info_id", name="uq_study_session_info"),)

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    template_info_id = Column(Integer, ForeignKey("study_template_required_infos.id"), nullable=False, index=True)
    disponible_en = Column(DateTime, nullable=True)
    minuto_disponible = Column(Numeric(12, 4), nullable=True)
    a_tiempo = Column(Boolean, nullable=True)
    confirmado_por = Column(String(120), nullable=True)
    motivo_correccion = Column(Text, nullable=True)

    sesion = relationship("StudySession", back_populates="infos")
    info_plantilla = relationship("StudyTemplateInfo")


class StudyPlatformEvent(Base):
    """Acción del participante en un módulo de la plataforma durante su sesión de postest."""
    __tablename__ = "study_platform_events"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("study_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    # Tarea que estaba en curso al guardar la acción (NULL si ninguna lo estaba).
    session_task_id = Column(Integer, ForeignKey("study_session_tasks.id", ondelete="CASCADE"), nullable=True)
    usuario = Column(String(120), nullable=False)
    accion = Column(String(30), nullable=False)
    metodo = Column(String(10), nullable=False)
    ruta = Column(String(300), nullable=False)
    parametros = Column(JSON, nullable=False, default=dict)
    objeto_id = Column(String(64), nullable=True)
    codigo_http = Column(Integer, nullable=False)
    creado_en = Column(DateTime, nullable=False, default=utcnow)
