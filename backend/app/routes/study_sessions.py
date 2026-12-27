"""Sesiones del estudio y padrón de participantes (solo con el módulo activo).

- Lectura: cualquier usuario autenticado. Las claves y los criterios solo los ve el observador (admin).
- Abrir, cargar fichas, cerrar y anular sesiones, y registrar participantes: solo `admin` (el observador).
- Iniciar una sesión de postest: `analyst`, que es quien ejecuta el ejercicio.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_current_user, log_audit, require_role, require_write_role
from app.core.database import get_db
from app.models.study_sessions import StudyParticipant, StudySession
from app.models.user import User
from app.schemas.study_sessions import ManualCaptureIn, ParticipantIn, SessionIn, VoidIn
from app.services.study_sessions import (
    StudyError, close_session, create_participant, create_session, load_session, manual_capture,
    session_dict, start_session, void_session,
)

router = APIRouter(prefix="/study", tags=["Indicadores del estudio"],
                   dependencies=[Depends(require_write_role("analyst"))])


def _http(exc: StudyError) -> HTTPException:
    return HTTPException(status_code=exc.status, detail=str(exc))


def _sesion_o_404(db: Session, session_id: int) -> StudySession:
    s = load_session(db, session_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    return s


@router.get("/participants", summary="Listar los participantes del estudio")
def list_participants(db: Session = Depends(get_db)):
    return [
        {"codigo": p.codigo, "perfil": p.perfil, "grado": p.grado, "activo": p.activo}
        for p in db.query(StudyParticipant).order_by(StudyParticipant.codigo).all()
    ]


@router.post("/participants", status_code=201, summary="Registrar un participante (solo código, sin nombre)")
def add_participant(data: ParticipantIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    try:
        p = create_participant(db, data)
    except StudyError as exc:
        raise _http(exc)
    log_audit(db, user, "study.participant.create", f"study/participants/{p.codigo}", f"{p.codigo} ({p.perfil})")
    return {"codigo": p.codigo, "perfil": p.perfil, "grado": p.grado, "activo": p.activo}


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
def begin_session(session_id: int, db: Session = Depends(get_db)):
    s = _sesion_o_404(db, session_id)
    try:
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
    return session_dict(_sesion_o_404(db, session_id), observador=True, detalle=True)
