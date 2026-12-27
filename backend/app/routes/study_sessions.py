"""Sesiones del estudio y padrón de participantes (solo con el módulo activo).

- Lectura: cualquier usuario autenticado. Las claves y los criterios solo los ve el observador (admin).
- Abrir, cargar fichas, cerrar y anular sesiones, y registrar participantes: solo `admin` (el observador).
- Iniciar una sesión de postest: `analyst`, que es quien ejecuta el ejercicio.
"""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, log_audit, require_role, require_write_role
from app.core.database import get_db
from app.models.study_sessions import StudyParticipant, StudySession
from app.models.user import User
from app.schemas.study_sessions import (
    FinishTaskIn, ManualCaptureIn, OverrideInfoIn, OverrideRegistroIn, OverrideTareaIn, ParticipantIn,
    ParticipantUserIn, SessionIn, VoidIn,
)
from app.services.study_results import recalcular_y_auditar
from app.services.study_sessions import (
    StudyError, bloquear_sesion, close_session, create_participant, create_session, exigir_ejecutor, finish_task,
    load_session, manual_capture, override_info, override_registro, override_tarea, registrar_informacion,
    resumen_participante, sesion_de_usuario, session_dict, start_session, start_task, vincular_usuario,
    void_session,
)

router = APIRouter(prefix="/study", tags=["Indicadores del estudio"],
                   dependencies=[Depends(require_write_role("analyst"))])


def _http(exc: StudyError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=str(exc))


def _participante_dict(db: Session, p: StudyParticipant) -> dict:
    usuario = db.get(User, p.usuario_id) if p.usuario_id else None
    return {"codigo": p.codigo, "perfil": p.perfil, "grado": p.grado, "activo": p.activo,
            "usuario": usuario.username if usuario else None}


def _sesion_o_404(db: Session, session_id: int) -> StudySession:
    s = load_session(db, session_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    return s


@router.get("/participants", summary="Listar los participantes del estudio")
def list_participants(db: Session = Depends(get_db)):
    return [_participante_dict(db, p) for p in db.query(StudyParticipant).order_by(StudyParticipant.codigo).all()]


@router.post("/participants", status_code=201, summary="Registrar un participante (solo código, sin nombre)")
def add_participant(data: ParticipantIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    try:
        p = create_participant(db, data)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.participant.create", f"study/participants/{p.codigo}", f"{p.codigo} ({p.perfil})")
    return _participante_dict(db, p)


@router.put("/participants/{codigo}/usuario", summary="Vincular un participante a su usuario de la plataforma")
def link_participant(codigo: str, data: ParticipantUserIn, db: Session = Depends(get_db),
                     user: User = Depends(require_role("admin"))):
    try:
        p = vincular_usuario(db, codigo, data.usuario)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.participant.link", f"study/participants/{codigo}", f"{codigo} -> {data.usuario}")
    return _participante_dict(db, p)


@router.get("/my-session", summary="Sesión de postest que debe ejecutar el usuario actual, o null")
def my_session(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = sesion_de_usuario(db, user)
    return session_dict(s, observador=False, detalle=True) if s else None


@router.get("/sessions", summary="Listar sesiones, con filtros por fase, participante y plantilla")
def list_sessions(
    fase: Optional[str] = None,
    participante_codigo: Optional[str] = None,
    template_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    q = db.query(StudySession)
    if fase:
        q = q.filter(StudySession.fase == fase)
    if participante_codigo:
        q = q.filter(StudySession.participante_codigo == participante_codigo)
    if template_id:
        q = q.filter(StudySession.template_id == template_id)
    return [session_dict(s, observador=False) for s in q.order_by(StudySession.id).all()]


@router.post("/sessions", status_code=201, summary="Abrir una sesión: un participante ejecuta un ejercicio en una fase")
def open_session(data: SessionIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    try:
        s = create_session(db, data, observador=user.username)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.session.create", f"study/sessions/{s.id}",
              f"{s.region}: {data.participante_codigo} en {data.fase}")
    return session_dict(_sesion_o_404(db, s.id), observador=True, detalle=True)


@router.get("/sessions/{session_id}", summary="Detalle de una sesión con sus fichas F-01, F-02 y F-03")
def get_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _sesion_o_404(db, session_id)
    return session_dict(s, observador=user.role == "admin", detalle=True)


@router.post("/sessions/{session_id}/start", summary="Iniciar el cronómetro de una sesión de postest")
def begin_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = _sesion_o_404(db, session_id)
    try:
        exigir_ejecutor(db, s, user, admite_observador=True)
        start_session(db, s)
    except StudyError as exc:
        raise _http(exc)
    return session_dict(_sesion_o_404(db, session_id), observador=False, detalle=True)


@router.post("/sessions/{session_id}/manual", summary="Cargar en bloque las fichas de un pretest (modo manual)")
def load_manual(session_id: int, data: ManualCaptureIn, db: Session = Depends(get_db),
                user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        manual_capture(db, s, data)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.session.manual", f"study/sessions/{session_id}",
              f"fichas transcritas por {user.username}")
    return session_dict(_sesion_o_404(db, session_id), observador=True, detalle=True)


@router.post("/sessions/{session_id}/close", summary="Cerrar una sesión con todas sus fichas resueltas")
def end_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        close_session(db, s)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.session.close", f"study/sessions/{session_id}", f"cerrada por {user.username}")
    recalcular_y_auditar(db, user, s)
    return session_dict(_sesion_o_404(db, session_id), observador=True, detalle=True)


@router.post("/sessions/{session_id}/void", summary="Anular una sesión con motivo (no cuenta en los resultados)")
def cancel_session(session_id: int, data: VoidIn, db: Session = Depends(get_db),
                   user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        void_session(db, s, data.motivo)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.session.void", f"study/sessions/{session_id}", data.motivo)
    recalcular_y_auditar(db, user, s)
    return session_dict(_sesion_o_404(db, session_id), observador=True, detalle=True)


def _vista(db: Session, session_id: int, user: User) -> dict:
    return session_dict(_sesion_o_404(db, session_id), observador=user.role == "admin", detalle=True)


@router.post("/sessions/{session_id}/tasks/{tarea_id}/start",
             summary="Iniciar el cronómetro de una tarea (la hora la guarda el servidor)")
def begin_task(session_id: int, tarea_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    bloquear_sesion(db, session_id)
    try:
        s = _sesion_o_404(db, session_id)
        exigir_ejecutor(db, s, user)
        start_task(db, s, tarea_id)
    except StudyError as exc:
        raise _http(exc)
    return _vista(db, session_id, user)


@router.post("/sessions/{session_id}/tasks/{tarea_id}/finish",
             summary="Finalizar la tarea en curso; si es incompleta, con motivo")
def end_task(session_id: int, tarea_id: int, data: FinishTaskIn, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    bloquear_sesion(db, session_id)
    try:
        s = _sesion_o_404(db, session_id)
        exigir_ejecutor(db, s, user)
        finish_task(db, s, tarea_id, data.incompleta, data.motivo, data.artefactos, data.respuesta)
    except StudyError as exc:
        raise _http(exc)
    return _vista(db, session_id, user)


@router.post("/sessions/{session_id}/infos/{info_id}/available",
             summary="El oficial marca la información como disponible en este momento")
def info_available(session_id: int, info_id: int, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    bloquear_sesion(db, session_id)
    try:
        registrar_informacion(db, _sesion_o_404(db, session_id), info_id, user.username, disponible=True)
    except StudyError as exc:
        raise _http(exc)
    return _vista(db, session_id, user)


@router.post("/sessions/{session_id}/infos/{info_id}/no-disponible",
             summary="El oficial marca la información como no disponible durante el ejercicio")
def info_unavailable(session_id: int, info_id: int, db: Session = Depends(get_db),
                     user: User = Depends(get_current_user)):
    bloquear_sesion(db, session_id)
    try:
        registrar_informacion(db, _sesion_o_404(db, session_id), info_id, user.username, disponible=False)
    except StudyError as exc:
        raise _http(exc)
    return _vista(db, session_id, user)


@router.get("/participants/{codigo}/resumen", summary="Acumulado del participante en una fase")
def participant_summary(codigo: str, fase: Literal["pretest", "postest"] = "postest",
                        db: Session = Depends(get_db)):
    if db.query(StudyParticipant).filter(StudyParticipant.codigo == codigo).first() is None:
        raise HTTPException(status_code=404, detail="Participante no encontrado")
    return resumen_participante(db, codigo, fase)


@router.patch("/sessions/{session_id}/tasks/{tarea_id}/override",
              summary="Corregir la evaluación de una tarea (solo observador, con motivo)")
def correct_task(session_id: int, tarea_id: int, data: OverrideTareaIn, db: Session = Depends(get_db),
                 user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        anterior, nuevo = override_tarea(db, s, tarea_id, data.correcta_final, data.motivo)
    except StudyError as exc:
        raise _http(exc)
    recalcular_y_auditar(db, user, s)
    log_audit(db, user, "study.evaluacion.override", f"study/sessions/{session_id}/tasks/{tarea_id}",
              f"correcta_final {anterior} -> {nuevo}. Motivo: {data.motivo.strip()}")
    return _vista(db, session_id, user)


@router.patch("/sessions/{session_id}/records/{registro_id}/override",
              summary="Corregir la integración de un registro de F-02 (solo observador, con motivo)")
def correct_record(session_id: int, registro_id: int, data: OverrideRegistroIn, db: Session = Depends(get_db),
                   user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        anterior, nuevo = override_registro(db, s, registro_id, data.integrado_final, data.motivo)
    except StudyError as exc:
        raise _http(exc)
    recalcular_y_auditar(db, user, s)
    log_audit(db, user, "study.evaluacion.override", f"study/sessions/{session_id}/records/{registro_id}",
              f"integrado_final {anterior} -> {nuevo}. Motivo: {data.motivo.strip()}")
    return _vista(db, session_id, user)


@router.patch("/sessions/{session_id}/infos/{info_id}/override",
              summary="Corregir una información de F-03 (solo observador, con motivo)")
def correct_info(session_id: int, info_id: int, data: OverrideInfoIn, db: Session = Depends(get_db),
                 user: User = Depends(require_role("admin"))):
    s = _sesion_o_404(db, session_id)
    try:
        anterior, nuevo = override_info(db, s, info_id, data.a_tiempo, data.motivo)
    except StudyError as exc:
        raise _http(exc)
    recalcular_y_auditar(db, user, s)
    log_audit(db, user, "study.evaluacion.override", f"study/sessions/{session_id}/infos/{info_id}",
              f"a_tiempo {anterior} -> {nuevo}. Motivo: {data.motivo.strip()}")
    return _vista(db, session_id, user)
