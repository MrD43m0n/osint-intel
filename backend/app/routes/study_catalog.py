"""Catálogo de ejercicios del estudio: consulta, congelamiento y nuevas versiones (solo con el módulo activo).

- Lectura: cualquier usuario autenticado.
- Congelar y crear versión nueva: solo `admin` (el observador de la tesis).
- La carga desde archivos no pasa por la API: es `python -m app.scripts.load_study_exercises`.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, selectinload

from app.core.auth import get_current_user, log_audit, require_role, require_write_role
from app.core.database import get_db
from app.models.study_catalog import StudyTemplate
from app.models.user import User
from app.services.study_catalog import CatalogError, freeze_template, new_version
from app.services.study_scenario import es_integrada

router = APIRouter(prefix="/study", tags=["Indicadores del estudio"],
                   dependencies=[Depends(require_write_role("analyst"))])


def _resumen(t: StudyTemplate) -> dict:
    return {
        "id": t.id,
        "codigo": t.codigo,
        "version": t.version,
        "titulo": t.titulo,
        "estado": t.estado,
        "revisado_por": t.revisado_por,
        "fecha_revision": t.fecha_revision.isoformat() if t.fecha_revision else None,
        "integrada": es_integrada(t),
        "n_tareas": len(t.tareas),
        "n_semillas": len(t.semillas),
        "n_registros": len(t.registros),
        "n_informaciones": len(t.informaciones),
    }


def _detalle(t: StudyTemplate, observador: bool) -> dict:
    """Detalle de la plantilla. Las claves de respuesta y los criterios de integración solo los ve el observador
    (admin): un participante que las viera podría responder sin hacer el ejercicio."""
    return {
        **_resumen(t),
        "escenario": t.escenario,
        "tareas": [{"id": x.id, "orden": x.orden, "tipo": x.tipo, "perfil": x.perfil,
                    "instruccion": x.instruccion, "modulo": x.modulo, "guia": x.guia,
                    **({"clave_respuesta": x.clave_respuesta} if observador else {})} for x in t.tareas],
        "semillas": [{"id": x.id, "clave": x.clave, "fuente": x.fuente, "tipo": x.tipo,
                      "contenido": x.contenido, "modulo": x.modulo} for x in t.semillas],
        "registros_requeridos": [{"id": x.id, "clave": x.clave, "descripcion": x.descripcion,
                                  "fuente_origen": x.fuente_origen,
                                  **({"criterio": x.criterio} if observador else {})} for x in t.registros],
        "informaciones_requeridas": [{"id": x.id, "clave": x.clave, "descripcion": x.descripcion,
                                      "plazo_min": x.plazo_min,
                                      **({"evidencia": x.evidencia} if observador else {})}
                                     for x in t.informaciones],
    }


def _cargar(db: Session, template_id: int) -> StudyTemplate:
    t = (
        db.query(StudyTemplate)
        .options(selectinload(StudyTemplate.tareas), selectinload(StudyTemplate.semillas),
                 selectinload(StudyTemplate.registros), selectinload(StudyTemplate.informaciones))
        .filter(StudyTemplate.id == template_id)
        .first()
    )
    if t is None:
        raise HTTPException(status_code=404, detail="Plantilla no encontrada")
    return t


@router.get("/templates", summary="Listar las plantillas de ejercicio y sus versiones")
def list_templates(db: Session = Depends(get_db)):
    rows = (
        db.query(StudyTemplate)
        .options(selectinload(StudyTemplate.tareas), selectinload(StudyTemplate.semillas),
                 selectinload(StudyTemplate.registros), selectinload(StudyTemplate.informaciones))
        .order_by(StudyTemplate.codigo, StudyTemplate.version)
        .all()
    )
    return [_resumen(t) for t in rows]


@router.get("/templates/{template_id}", summary="Detalle de una plantilla: tareas, semillas y cotejos")
def get_template(template_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _detalle(_cargar(db, template_id), observador=user.role == "admin")


@router.post(
    "/templates/{template_id}/freeze",
    summary="Congelar una plantilla completa (ya no se puede editar)",
)
def freeze(template_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    t = _cargar(db, template_id)
    try:
        freeze_template(db, t, user.username)
    except CatalogError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    log_audit(db, user, "study.template.freeze", f"study/templates/{t.id}",
              f"{t.codigo} v{t.version} congelada por {user.username}")
    return _detalle(_cargar(db, template_id), observador=True)


@router.post(
    "/templates/{template_id}/new-version",
    status_code=201,
    summary="Crear una versión nueva en borrador a partir de una plantilla congelada",
)
def create_version(template_id: int, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    source = _cargar(db, template_id)
    try:
        nueva = new_version(db, source)
    except CatalogError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    log_audit(db, user, "study.template.new_version", f"study/templates/{nueva.id}",
              f"{nueva.codigo} v{nueva.version} creada desde v{source.version} por {user.username}")
    return _detalle(_cargar(db, nueva.id), observador=True)
