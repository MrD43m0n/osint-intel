"""Datos de demostración del módulo de estudio (DEMO, purgables).

Son datos FICTICIOS para mostrar la pantalla y verificar el cálculo. Nunca cuentan como datos de la
investigación: cada sesión lleva demo=true, el participante es P99 con grado «DEMO», y la purga los
borra todos. No se usan para ningún resultado de la tesis.

- sembrar_demo: una sesión de E01 en postest, completa y cerrada, con tiempos reales cortos.
- purgar_demo: sin confirmar solo cuenta; con confirmar=True borra las sesiones demo, el participante
  demo (si no tiene otras sesiones) y recalcula los resultados afectados. Deja bitácora study.demo.purge.
"""
from sqlalchemy.orm import Session

from app.core.auth import log_audit
from app.models.study_catalog import StudyTemplate
from app.models.study_results import StudyResult
from app.models.study_sessions import StudyParticipant, StudySession
from app.schemas.study_sessions import ParticipantIn, SessionIn
from app.services.study_results import calcular_ejercicio, recalcular_y_auditar
from app.services.study_scenario import es_integrada
from app.services.study_sessions import (
    close_session, create_participant, create_session, finish_task, load_session, override_tarea,
    registrar_informacion, start_session, start_task,
)

CODIGO_DEMO = "P99"
GRADO_DEMO = "DEMO"
OBSERVADOR_DEMO = "demo"
ARTEFACTOS_CONSULTA = ["E01-S02", "E01-S04"]


class DemoError(Exception):
    pass


def _sesiones_demo(db: Session) -> list[StudySession]:
    return db.query(StudySession).filter(StudySession.demo.is_(True)).all()


def sembrar_demo(db: Session) -> str:
    # Usa la última versión congelada de E01 anterior a los ejercicios de la plataforma: esos exigen
    # un participante que trabaje en los módulos, y aquí solo se muestran datos en los indicadores.
    plantilla = next((t for t in db.query(StudyTemplate)
                      .filter_by(codigo="E01", estado="congelado")
                      .order_by(StudyTemplate.version.desc()) if not es_integrada(t)), None)
    if plantilla is None:
        raise DemoError("E01 debe estar cargado y congelado: ejecuta load_study_exercises y congela la plantilla.")
    existente = next((s for s in _sesiones_demo(db) if s.estado != "anulada"), None)
    if existente is not None:
        return f"Ya existe la sesión demo {existente.id}; no se crea otra."

    if db.query(StudyParticipant).filter_by(codigo=CODIGO_DEMO).one_or_none() is None:
        create_participant(db, ParticipantIn(codigo=CODIGO_DEMO, perfil="operador", grado=GRADO_DEMO))
    s = create_session(db, SessionIn(
        template_id=plantilla.id, fase="postest", participante_codigo=CODIGO_DEMO,
        modo_captura="sistema", demo=True, notas="DEMO: datos ficticios, purgables",
    ), observador=OBSERVADOR_DEMO)
    s = start_session(db, s)
    for tarea in sorted(s.tareas, key=lambda f: f.tarea_plantilla.orden):
        start_task(db, s, tarea.id)
        arte = ARTEFACTOS_CONSULTA if tarea.tarea_plantilla.tipo == "consulta" else []
        finish_task(db, s, tarea.id, incompleta=False, motivo=None, artefactos=arte)
    s = load_session(db, s.id)
    # Una corrección ficticia para que el cálculo de D1 tenga datos que mostrar.
    override_tarea(db, s, next(f.id for f in s.tareas if f.tarea_plantilla.orden == 1), True,
                   "DEMO: corrección ficticia para mostrar el cálculo")
    s = load_session(db, s.id)
    for i, info in enumerate(sorted(s.infos, key=lambda f: f.id)):
        registrar_informacion(db, s, info.id, OBSERVADOR_DEMO, disponible=(i == 0))
    s = load_session(db, s.id)
    close_session(db, s)
    recalcular_y_auditar(db, None, load_session(db, s.id))
    return f"Sesión demo {s.id} creada: E01, postest, {CODIGO_DEMO}, cerrada."


def purgar_demo(db: Session, confirmar: bool = False) -> dict:
    sesiones = _sesiones_demo(db)
    claves = {(s.template_id, s.version, s.fase) for s in sesiones}
    participantes = (db.query(StudyParticipant)
                     .filter_by(codigo=CODIGO_DEMO, grado=GRADO_DEMO).all())
    resumen = {"sesiones": len(sesiones), "participantes": len(participantes),
               "resultados": db.query(StudyResult).filter(StudyResult.demo.is_(True)).count(),
               "confirmado": confirmar}
    if not confirmar:
        return resumen

    for s in sesiones:
        db.delete(s)
    db.flush()
    for p in participantes:
        if db.query(StudySession).filter_by(participante_codigo=p.codigo).count() == 0:
            db.delete(p)
    db.commit()
    for template_id, version, fase in claves:
        calcular_ejercicio(db, template_id, version, fase)
    log_audit(db, None, "study.demo.purge", "study",
              f"sesiones={resumen['sesiones']} participantes={resumen['participantes']}")
    return resumen
