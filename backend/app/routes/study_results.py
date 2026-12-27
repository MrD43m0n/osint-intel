"""Resultados del estudio: indicadores por ejercicio, resumen, progreso y exportación CSV (bajo /study).

Lectura para cualquier usuario autenticado. Las filas de evaluación con detalle solo se muestran al observador.
"""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services import study_results as servicio
from app.services.study_sessions import load_session, session_dict

router = APIRouter(prefix="/study", tags=["Indicadores del estudio"], dependencies=[Depends(get_current_user)])


@router.get("/results/exercises", summary="Valores oficiales por ejercicio y fase")
def results_exercises(db: Session = Depends(get_db)):
    return {"items": servicio.listar_resultados(db)}


@router.get("/results/summary", summary="Promedio por fase, variación y pares completos")
def results_summary(db: Session = Depends(get_db)):
    return servicio.resumen_global(db)


@router.get("/results/progress", summary="Avance de la recolección por ejercicio, participante y fase")
def results_progress(db: Session = Depends(get_db)):
    return servicio.progreso(db)


@router.get("/results/sessions/{session_id}", summary="Indicadores de una sesión (informativo)")
def results_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    s = load_session(db, session_id)
    if s is None:
        raise HTTPException(status_code=404, detail="la sesión no existe")
    observador = user.role == "admin"
    return {
        "sesion": session_dict(s, observador=observador, detalle=True),
        "indicadores": servicio.indicadores_sesion(db, s),
    }


_EXPORTACIONES = {"ancho": servicio.csv_ancho, "largo": servicio.csv_largo, "tareas": servicio.csv_tareas}


@router.get("/export/{formato}.csv", summary="Exportación CSV: ancho, largo o tareas")
def export_csv(formato: Literal["ancho", "largo", "tareas"], db: Session = Depends(get_db)):
    contenido = _EXPORTACIONES[formato](db)
    return Response(
        content=contenido.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="estudio_{formato}.csv"'},
    )
